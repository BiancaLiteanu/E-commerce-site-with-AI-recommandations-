<?php
$url = 'http://localhost/user/backend/upload_and_search.php';
$imagePath = 'd:/xampp/htdocs/datasets/zara/204848336/4101010800_6_1_1.jpg';

$cfile = new CURLFile($imagePath, 'image/jpeg', 'test_image.jpg');

$postData = [
    'image' => $cfile,
    'category' => '',
    'subcategory' => ''
];

$ch = curl_init();
curl_setopt($ch, CURLOPT_URL, $url);
curl_setopt($ch, CURLOPT_POST, 1);
curl_setopt($ch, CURLOPT_POSTFIELDS, $postData);
curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);

$result = curl_exec($ch);
curl_close($ch);

echo "RAW RESPONSE:\n";
echo $result;
?>
