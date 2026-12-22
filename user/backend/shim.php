<?php
ini_set('display_errors', 1);
error_reporting(E_ALL);

$_SERVER['REQUEST_METHOD'] = 'POST';
$_FILES = [
    'image' => [
        'name' => 'test.jpg',
        'type' => 'image/jpeg',
        'tmp_name' => 'd:/xampp/htdocs/datasets/zara/204848336/4101010800_6_1_1.jpg', // dummy path for local simulation
        'error' => UPLOAD_ERR_OK,
        'size' => 123
    ]
];

// mock move_uploaded_file behavior since it fails on CLI if not genuinely uploaded via HTTP POST
function move_uploaded_file($filename, $destination) {
    return copy($filename, $destination);
}

require 'upload_and_search.php';
?>
