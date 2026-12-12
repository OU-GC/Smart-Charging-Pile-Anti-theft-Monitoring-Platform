// Client-side checks for the login and registration forms.
// register.php validates again on the server; these checks only improve the user experience.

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
