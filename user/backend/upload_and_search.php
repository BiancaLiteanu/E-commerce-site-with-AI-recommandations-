<?php
// Primeste imaginea uploadata de user, o salveaza temporar, ruleaza search.py si returneaza produse similare
// Erorile PHP sunt loggate, nu afisate, ca sa nu strice JSON-ul returnat
ini_set('display_errors', 1);
ini_set('log_errors', 1);
error_reporting(E_ALL);
ini_set('error_log', __DIR__ . '/php_errors.log');

require './include/db.php';

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    if (!isset($_FILES['image']) || $_FILES['image']['error'] !== UPLOAD_ERR_OK) {
        echo json_encode(['error' => 'No image uploaded or upload error.']);
        exit;
    }

    $category = isset($_POST['category']) ? $_POST['category'] : '';
    $subcategory = isset($_POST['subcategory']) ? $_POST['subcategory'] : '';

    // User requested to invoke the Python script directly instead of via the Flask proxy.
    $uploadDir = '../uploads/';
    if (!is_dir($uploadDir)) {
        mkdir($uploadDir, 0777, true);
    }
    
    // Generam un nume unic pentru fisier ca sa evitam suprascrierile la upload-uri simultane
    $fileInfo = pathinfo($_FILES['image']['name']);
    $extension = isset($fileInfo['extension']) ? $fileInfo['extension'] : 'jpg';
    $tmpName = uniqid('search_') . '.' . $extension;
    $targetPath = $uploadDir . $tmpName;

    if (!move_uploaded_file($_FILES['image']['tmp_name'], $targetPath)) {
        echo json_encode(['error' => 'Failed to move uploaded image to storage.']);
        exit;
    }

    $absoluteImagePath = realpath($targetPath);
    // Escape backslashes for python script
    $absoluteImagePath = str_replace('\\', '/', $absoluteImagePath);

    $pythonScript = realpath(__DIR__ . '/../../search.py');
    
    // Command to execute python script, handling paths with spaces appropriately.
    $command = "python " . escapeshellarg($pythonScript) . " " . escapeshellarg($absoluteImagePath) . " " . escapeshellarg($category) . " " . escapeshellarg($subcategory);
    
    // Attempt to capture standard output and discard standard error 
    // to keep json pristine, or merge them to debug if needed.
    // We'll capture stdout directly. If script fails or output contains stray errors, json_decode will return null.
    $output = shell_exec($command);
    
    // Don't auto delete file immediately here if it's referenced after or needed for UI, but originally you did @unlink
    // @unlink($targetPath);

    if (empty($output)) {
        echo json_encode(['error' => 'No output from Python script. Ensure python is installed and search.py path is correct.']);
        exit;
    }

    // Bibliotecile Python pot printa warnings inainte de JSON - extragem doar array-ul JSON
    preg_match('/\[.*\]/s', $output, $matches);
    $jsonToDecode = $output;
    if (isset($matches[0])) {
         $jsonToDecode = $matches[0];
    }
    
    $productIds = json_decode($jsonToDecode, true);
    
    if ($productIds === null || !is_array($productIds)) {
        echo json_encode([
            'error' => 'The python script threw an error. Make sure torch/pandas are accessible in this environment.', 
            'debug_output' => $output
        ]);
        exit;
    }
    
    if (empty($productIds)) {
        echo json_encode(['products' => []]);
        exit;
    }

    // Luam detaliile produselor (nume, pret, imagini) pentru ID-urile returnate de Python
    // Folosim placeholders dinamici ca sa nu limitam numarul de rezultate
    $placeholders = implode(',', array_fill(0, count($productIds), '?'));
    $sql = "SELECT * FROM processed_products WHERE product_id IN ($placeholders)";
    
    $stmt = $conn->prepare($sql);
    $types = str_repeat('s', count($productIds));
    $stmt->bind_param($types, ...$productIds);
    $stmt->execute();
    $result = $stmt->get_result();

    // Construim un map pid->produs ca sa putem pastra ordinea din Python (dupa similaritate)
    $products = [];
    $product_map = [];
    while ($row = $result->fetch_assoc()) {
        $product_map[$row['product_id']] = $row;
    }

    // Iterăm dupa $productIds (ordonat dupa scor) nu dupa rezultatul SQL (ordine arbitrara)
    foreach ($productIds as $pid) {
        if (isset($product_map[$pid])) {
            $products[] = $product_map[$pid];
        }
    }

    echo json_encode(['products' => $products]);
}
?>
