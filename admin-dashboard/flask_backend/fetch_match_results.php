<?php
error_reporting(E_ALL);
ini_set('display_errors', 1);

header("Access-Control-Allow-Origin: *");
header('Content-Type: application/json');
$conn = new mysqli('localhost', 'root', '', 'roommate_ai', 3307);
if ($conn->connect_error) {
    die(json_encode(["error" => "Connection failed: " . $conn->connect_error]));
}

$sql = "
SELECT 
    mr.id, 
    up1.name AS user_name, 
    up2.name AS matched_with_name,
    mr.score, 
    mr.room_number, 
    mr.created_at
FROM 
    match_results mr
JOIN 
    user_profiles up1 ON mr.user_id = up1.id
JOIN 
    user_profiles up2 ON mr.matched_with_id = up2.id
ORDER BY 
    mr.created_at DESC;
";

$result = $conn->query($sql);
$data = [];

if ($result && $result->num_rows > 0) {
    while ($row = $result->fetch_assoc()) {
        $data[] = $row;
    }
}

echo json_encode($data);
$conn->close();
?>
