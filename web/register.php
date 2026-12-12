<?php
$error = '';
$success = '';

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    require __DIR__ . '/includes/db.php';

    $User_ID = $_POST['User_ID'] ?? '';
    $User_Password = $_POST['User_Password'] ?? '';

    // Server-side validation, same rules as the form: letters and digits only,
    // and the user ID must fit the 64-character column
    if (!preg_match('/^[A-Za-z0-9]{1,64}$/', $User_ID) || !preg_match('/^[A-Za-z0-9]+$/', $User_Password)) {
        $error = '帳號和密碼僅能包含英文字母和數字（帳號至多 64 字元）。';
    } else {
        // Reject a user ID that is already taken
        $check = $db->prepare('SELECT COUNT(*) FROM ganai_user WHERE User_ID = ?');
        $check->execute([$User_ID]);

        if ($check->fetchColumn() > 0) {
            $error = '帳號已存在，請使用其他帳號註冊。';
        } else {
            try {
                $stmt = $db->prepare('INSERT INTO ganai_user (User_ID, User_Password, User_Photo) VALUES (?, ?, ?)');
                $stmt->execute([
                    $User_ID,
                    password_hash($User_Password, PASSWORD_DEFAULT), // Store only the hash
                    'user_images/default-avatar.jpg',                // Default avatar
                ]);
                $success = '註冊成功，您現在可以登入。';
            } catch (PDOException $e) {
                // The same ID was registered between the check above and this insert
                if ($e->getCode() !== '23000') {
                    throw $e;
                }
                $error = '帳號已存在，請使用其他帳號註冊。';
            }
        }
    }
}
?>
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>註冊帳號 - 智慧充電樁防盜監控平台</title>
    <link rel="stylesheet" href="assets/css/style.css">
    <script src="assets/js/validation.js"></script>
</head>
<body class="bg-photo">
    <div class="form-card">
        <p class="form-title">註冊帳號</p>

        <?php if ($success): ?>
            <div class="success-message"><?php echo htmlspecialchars($success); ?></div>
            <p><a href="login.php">前往登入</a>　<a href="index.html">返回主頁</a></p>
        <?php else: ?>
            <?php if ($error): ?>
                <div class="error-message"><?php echo htmlspecialchars($error); ?></div>
            <?php endif; ?>

            <form action="register.php" method="post" onsubmit="return validateRegisterForm(this)">
                <label for="User_ID">帳號：</label>
                <input type="text" id="User_ID" name="User_ID" required>

                <label for="User_Password">密碼：</label>
                <input type="password" id="User_Password" name="User_Password" required>

                <input type="submit" class="btn btn-block" name="apply" value="註冊">
            </form>

            <p><a href="index.html">返回主頁</a></p>
        <?php endif; ?>
    </div>
</body>
</html>
