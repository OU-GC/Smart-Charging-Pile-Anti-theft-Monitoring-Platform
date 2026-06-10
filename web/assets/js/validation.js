// 表單前端驗證（登入 / 註冊共用）
// 注意：伺服器端（register.php）仍會再次驗證，前端僅為使用體驗。

function validateLoginForm(form) {
    if (form.User_ID.value === "" || form.User_Password.value === "") {
        alert("請輸入有效帳號和密碼");
        return false;
    }
    return true;
}

function validateRegisterForm(form) {
    var pattern = /^[A-Za-z0-9]+$/;

    if (form.User_ID.value === "" || form.User_Password.value === "") {
        alert("請輸入有效帳號和密碼");
        return false;
    }

    if (!pattern.test(form.User_ID.value) || !pattern.test(form.User_Password.value)) {
        alert("帳號和密碼僅能包含英文字母和數字");
        return false;
    }
    return true;
}
