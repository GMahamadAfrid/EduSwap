
document.addEventListener("DOMContentLoaded", function () {
    const profileForm = document.querySelector("form");

    if (!profileForm) return;

    // Restore the previous scroll position after the page reloads.
    const savedScrollPosition = sessionStorage.getItem("profileScrollPosition");

    if (savedScrollPosition !== null) {
        window.scrollTo(0, Number(savedScrollPosition));
        sessionStorage.removeItem("profileScrollPosition");
    }

    // Remember the scroll position when the form is submitted.
    profileForm.addEventListener("submit", function () {
        sessionStorage.setItem(
            "profileScrollPosition",
            window.scrollY
        );
    });
});
