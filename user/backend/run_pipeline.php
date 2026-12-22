<?php
// user/backend/run_pipeline.php
// Async background script: Export DB -> Run Python ML -> Re-import recommendations
// This script is launched via pclose/popen so it doesn't block the web request.

ini_set('display_errors', 0);
ini_set('log_errors', 1);
error_reporting(E_ALL);

require __DIR__ . '/include/db.php';

$projectRoot = 'D:\\xampp\\htdocs';
$datasetsDir = $projectRoot . '\\datasets';

// ========== STEP 1: Export customer_behaviour table to CSV ==========
$csvPath = $datasetsDir . '\\customer_behaviour.csv';
$result = $conn->query("SELECT id, customer_id, product_id, times_clicked, times_purchased, last_clicked, last_purchased FROM customer_behaviour ORDER BY id");

$fp = fopen($csvPath, 'w');
// Write header
fputcsv($fp, ['id', 'customer_id', 'product_id', 'times_clicked', 'times_purchased', 'last_clicked', 'last_purchased']);
while ($row = $result->fetch_assoc()) {
    fputcsv($fp, $row);
}
fclose($fp);

// ========== STEP 2: Run the Python recommendation engine ==========
$pythonCmd = "\"C:\\Python314\\python.exe\" \"$projectRoot\\generate_recommendations.py\"";
chdir($projectRoot);
exec($pythonCmd, $output, $returnCode);

if ($returnCode !== 0) {
    error_log("run_pipeline.php: Python script failed with code $returnCode. Output: " . implode("\n", $output));
    exit(1);
}

// ========== STEP 3: Re-import recommendations.csv into MySQL ==========
$recCsv = $datasetsDir . '\\recommendations.csv';
if (!file_exists($recCsv)) {
    error_log("run_pipeline.php: recommendations.csv not found after Python run.");
    exit(1);
}

// Dezactivam FK checks temporar ca sa putem face TRUNCATE fara erori
// Recomandările se înlocuiesc complet - nu are sens să le actualizăm individual
$conn->query("SET FOREIGN_KEY_CHECKS = 0");
$conn->query("TRUNCATE TABLE recommendations");
$conn->query("SET FOREIGN_KEY_CHECKS = 1");

$fp = fopen($recCsv, 'r');
$header = fgetcsv($fp); // skip header

$stmt = $conn->prepare("INSERT INTO recommendations (id, user_id, product_id, score, `rank`) VALUES (?, ?, ?, ?, ?)");

while (($row = fgetcsv($fp)) !== false) {
    $id = intval($row[0]);
    $user_id = intval($row[1]);
    $product_id = $row[2];
    $score = floatval($row[3]);
    $rank = intval($row[4]);
    $stmt->bind_param("iisdi", $id, $user_id, $product_id, $score, $rank);
    $stmt->execute();
}
fclose($fp);

exit(0);
?>
