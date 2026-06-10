<?php
session_start();

// 未登入導向登入頁
if (!isset($_SESSION['User_ID_SESSION'])) {
    header('Location: login.php');
    exit;
}

require __DIR__ . '/includes/db.php';

$User_ID = $_SESSION['User_ID_SESSION'];
$uploadError = '';

// 處理照片上傳：僅接受 JPG / PNG，檔名由系統重新產生（不可沿用使用者檔名）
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

        // 以帳號 + 時間戳產生檔名，避免檔名衝突與路徑注入
        $safeId = preg_replace('/[^A-Za-z0-9_-]/', '_', $User_ID);
        $photoName = $safeId . '_' . time() . '.' . $ext;

        if (move_uploaded_file($_FILES['photo']['tmp_name'], $uploadDir . $photoName)) {
            // 刪除舊照片（保留預設頭像），避免檔案堆積；僅允許刪除 user_images 內的檔案
            $stmt = $db->prepare('SELECT User_Photo FROM ganai_user WHERE User_ID = ?');
            $stmt->execute([$User_ID]);
            $oldPhoto = $stmt->fetchColumn();
            if ($oldPhoto && $oldPhoto !== 'user_images/default-avatar.jpg') {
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
}

// 取得目前照片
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

        <!-- 顯示辨識結果的區域 -->
        <div class="recognition-result" id="recognition-result">尚未有辨識結果</div>

        <p class="logout-link"><a href="logout.php">登出</a></p>
    </div>
</body>
</html>
