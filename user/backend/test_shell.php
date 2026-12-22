<?php
$pythonScript = 'd:/xampp/htdocs/search.py';
$absoluteImagePath = 'd:/xampp/htdocs/datasets/zara/204848336/4101010800_6_1_1.jpg';
$command = "python " . escapeshellarg($pythonScript) . " " . escapeshellarg($absoluteImagePath) . " 2>&1";
echo "Executing: $command\n";
$output = shell_exec($command);
echo "SHELL EXEC OUTPUT: \n" . $output;
?>
