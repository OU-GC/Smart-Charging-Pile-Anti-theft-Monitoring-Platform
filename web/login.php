<?php
session_start();

$error = '';

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    require __DIR__ . '/includes/db.php';

    $User_ID = $_POST['User_ID'] ?? '';
    $User_Password = $_POST['User_Password'] ?? '';

    // Look up the password hash and check it with password_verify()
    $stmt = $db->prepare('SELECT User_ID, User_Password FROM ganai_user WHERE User_ID = ?');
    $stmt->execute([$User_ID]);
    $user = $stmt->fetch(PDO::FETCH_ASSOC);

    if ($user && password_verify($User_Password, $user['User_Password'])) {
        session_regenerate_id(true); // Prevent session fixation
        $_SESSION['User_ID_SESSION'] = $user['User_ID'];
        header('Location: dashboard.php');
        exit;
    }

    $error = '登入失敗，請輸入正確的帳號密碼。';
}
?>
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>登入 - 智慧充電樁防盜監控平台</title>
    <link rel="stylesheet" href="assets/css/style.css">
    <script src="assets/js/validation.js"></script>
</head>
<body class="bg-photo">
    <div class="form-card">
        <p class="form-title">登入</p>

        <?php if ($error): ?>
            <div class="error-message"><?php echo htmlspecialchars($error); ?></div>
        <?php endif; ?>

        <form action="login.php" method="post" autocomplete="off" onsubmit="return validateLoginForm(this)">
            <label for="User_ID">帳號：</label>
            <input type="text" id="User_ID" name="User_ID" required autocomplete="off">

            <label for="User_Password">密碼：</label>
            <input type="password" id="User_Password" name="User_Password" required autocomplete="off">

            <input type="submit" class="btn btn-block" value="登入">
        </form>

        <p><a href="index.html">返回主頁</a></p>
    </div>
</body>
</html>
