<?php
// user/backend/recommendations.php
// Serves personalized recommendations from the pre-computed recommendations table,
// blended with products from recently browsed categories for responsiveness.
ini_set('display_errors', 0);
ini_set('log_errors', 1);
require './include/db.php';

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');

if($_SERVER['REQUEST_METHOD'] === "GET") {
    $user_id = isset($_GET['user_id']) ? intval($_GET['user_id']) : 0;
    
    if ($user_id > 0) {
        // 1. Luam primele 12 recomandari pre-calculate de ML pentru acest user
        // JOIN cu processed_products ca sa avem si detaliile produsului (nume, pret, imagini)
        $stmt = $conn->prepare("
            SELECT p.*, r.score as rec_score, r.rank as rec_rank
            FROM recommendations r
            JOIN processed_products p ON r.product_id = p.product_id
            WHERE r.user_id = ?
            ORDER BY r.rank ASC
            LIMIT 12
        ");
        $stmt->bind_param("i", $user_id);
        $stmt->execute();
        $result = $stmt->get_result();
        
        $mlProducts = array();
        $mlProductIds = array();
        while($row = $result->fetch_assoc()) {
            $mlProducts[] = $row;
            $mlProductIds[] = $row['product_id'];
        }

        // 2. Gasim categoriile din care a dat click sau a cumparat in ultimele 24 ore
        // Folosim acestea ca sa completam recomandarile ML cu produse din aceleasi categorii
        $stmt = $conn->prepare("
            SELECT DISTINCT p.category, p.subcategory
            FROM customer_behaviour cb
            JOIN processed_products p ON cb.product_id = p.product_id
            WHERE cb.customer_id = ? 
              AND (cb.last_clicked >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
                   OR cb.last_purchased >= DATE_SUB(NOW(), INTERVAL 24 HOUR))
            ORDER BY GREATEST(COALESCE(cb.last_clicked, '2000-01-01'), COALESCE(cb.last_purchased, '2000-01-01')) DESC
            LIMIT 3
        ");
        $stmt->bind_param("i", $user_id);
        $stmt->execute();
        $recentCategories = $stmt->get_result()->fetch_all(MYSQLI_ASSOC);

        // 3. Luam produse din categoriile recente, excludem ce e deja in lista ML
        $recentProducts = array();
        if (!empty($recentCategories)) {
            foreach ($recentCategories as $cat) {
                // Exclude products already in ML results
                $excludeList = !empty($mlProductIds) ? implode("','", array_map(function($id) use ($conn) { return $conn->real_escape_string($id); }, $mlProductIds)) : '';
                
                $sql = "SELECT * FROM processed_products 
                        WHERE category = ? AND subcategory = ?";
                if ($excludeList) {
                    $sql .= " AND product_id NOT IN ('$excludeList')";
                }
                $sql .= " ORDER BY RAND() LIMIT 4";
                
                $stmt = $conn->prepare($sql);
                $stmt->bind_param("ss", $cat['category'], $cat['subcategory']);
                $stmt->execute();
                $result = $stmt->get_result();
                while ($row = $result->fetch_assoc()) {
                    $recentProducts[] = $row;
                }
            }
        }

        // 4. Combinam: produsele din categorii recente apar primele, apoi cele ML
        // Asa userul vede imediat ceva relevant chiar daca ML-ul nu e actualizat
        $allProducts = array_merge($recentProducts, $mlProducts);
        
        // Deduplicate by product_id
        $seen = array();
        $finalProducts = array();
        foreach ($allProducts as $p) {
            if (!isset($seen[$p['product_id']])) {
                $seen[$p['product_id']] = true;
                $finalProducts[] = $p;
            }
        }
        
        // Cap at 20
        $finalProducts = array_slice($finalProducts, 0, 20);

        if (count($finalProducts) > 0) {
            echo json_encode(['products' => $finalProducts, 'type' => 'personalized']);
            exit();
        }
    }
    
    // Fallback: generic featured products
    $stmt = $conn->prepare("SELECT * FROM processed_products WHERE category = 'Woman' AND subcategory = 'Dresses' LIMIT 20");
    $stmt->execute();
    $result = $stmt->get_result();
    $products = array();
    while($row = $result->fetch_assoc()) {
        array_push($products, $row);
    }
    echo json_encode(['products' => $products, 'type' => 'generic']);
    exit();
}
?>
