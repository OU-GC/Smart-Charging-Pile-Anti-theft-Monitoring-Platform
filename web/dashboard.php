<?php
session_start();

// Redirect to the login page if not logged in
if (!isset($_SESSION['User_ID_SESSION'])) {
    header('Location: login.php');
    exit;
}

require __DIR__ . '/includes/db.php';

$User_ID = $_SESSION['User_ID_SESSION'];
$uploadError = '';

// Photo upload: JPG / PNG only; the server generates the file name instead of using the uploaded one
if ($_SERVER['REQUEST_METHOD'] === 'POST' && isset($_FILES['photo']) && $_FILES['photo']['error'] === UPLOAD_ERR_OK) {
    $uploadDir = __DIR__ . '/user_images/';
    $allowed = ['jpg' => 'image/jpeg', 'jpeg' => 'image/jpeg', 'png' => 'image/png'];
    $ext = strtolower(pathinfo($_FILES['photo']['name'], PATHINFO_EXTENSION));
    $imageInfo = @getimagesize($_FILES['photo']['tmp_name']);

    if ($_FILES['photo']['size'] > 10 * 1024 * 1024) {
        $uploadError = '檔案過大，上限 10MB。';
    } elseif (!isset($allowed[$ext]) || $imageInfo === false || $imageInfo['mime'] !== $allowed[$ext]) {
        $uploadError = '僅接受 JPG / PNG 圖片檔。';
    } else {
        if (!is_dir($uploadDir)) {
            mkdir($uploadDir, 0755, true);
        }

        // Name the file <user ID>_<timestamp> to avoid collisions and path injection
        $safeId = preg_replace('/[^A-Za-z0-9_-]/', '_', $User_ID);
        $photoName = $safeId . '_' . time() . '.' . $ext;

        if (move_uploaded_file($_FILES['photo']['tmp_name'], $uploadDir . $photoName)) {
            // Delete the previous photo, but never the default avatar, the file just uploaded
            // (two uploads in the same second share a name) or anything outside user_images/
            $stmt = $db->prepare('SELECT User_Photo FROM ganai_user WHERE User_ID = ?');
            $stmt->execute([$User_ID]);
            $oldPhoto = $stmt->fetchColumn();
            if ($oldPhoto && $oldPhoto !== 'user_images/default-avatar.jpg' && $oldPhoto !== 'user_images/' . $photoName) {
                $oldPath = realpath(__DIR__ . '/' . $oldPhoto);
                if ($oldPath && strpos($oldPath, realpath($uploadDir)) === 0) {
                    @unlink($oldPath);
                }
            }

            $stmt = $db->prepare('UPDATE ganai_user SET User_Photo = ? WHERE User_ID = ?');
            $stmt->execute(['user_images/' . $photoName, $User_ID]);
        } else {
            $uploadError = '照片上傳失敗！';
        }
    }
} elseif ($_SERVER['REQUEST_METHOD'] === 'POST') {
    // PHP rejected the upload before this script ran, usually because the file exceeds
    // upload_max_filesize or post_max_size in php.ini
    $uploadError = '照片上傳失敗，檔案可能超過伺服器上限（' . ini_get('upload_max_filesize') . '）。';
}

// Current photo
$stmt = $db->prepare('SELECT User_Photo FROM ganai_user WHERE User_ID = ?');
$stmt->execute([$User_ID]);
$User_Photo = $stmt->fetchColumn() ?: null;
?>
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>智慧充電樁防盜監控平台</title>
    <link rel="stylesheet" href="assets/css/style.css">
    <script src="assets/js/dashboard.js"></script>
</head>
<body class="bg-photo" onload="startService()">
    <div class="card">
        <h3>車主：<?php echo htmlspecialchars($User_ID); ?></h3>
        <input type="hidden" id="user-id" value="<?php echo htmlspecialchars($User_ID); ?>">

        <?php if ($User_Photo): ?>
            <img src="<?php echo htmlspecialchars($User_Photo); ?>" alt="用戶照片" style="max-width: 200px; margin-bottom: 20px;">
        <?php else: ?>
            <p>尚未上傳照片</p>
        <?php endif; ?>

        <?php if ($uploadError): ?>
            <div class="error-message"><?php echo htmlspecialchars($uploadError); ?></div>
        <?php endif; ?>

        <div class="upload-section">
            <form method="post" enctype="multipart/form-data">
                <label for="photo">上傳照片：</label>
                <input type="file" name="photo" id="photo" accept="image/jpeg,image/png" required>
                <button type="submit" class="btn">上傳 / 更新</button>
            </form>
        </div>

        <!-- Live recognition result, updated by dashboard.js -->
        <div class="recognition-result" id="recognition-result">尚未有辨識結果</div>

        <p class="logout-link"><a href="logout.php">登出</a></p>
    </div>
</body>
</html>
