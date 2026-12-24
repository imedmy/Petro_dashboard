document.addEventListener('DOMContentLoaded', function () {
    const button = document.getElementById('choose-feature-btn');
    const featureList = document.getElementById('feature-list');

    if (button && featureList) {
        button.addEventListener('click', function () {
            // يمكنك فتح نافذة منبثقة أو تحويل إلى صفحة أخرى
            alert("Ouverture de la fenêtre de choix de la caractéristique");
            // أو استخدم window.location:
            // window.location.href = "/features/select/";
        });
    } else {
        console.warn("Bouton ou liste des caractéristiques introuvable dans la page.");
    }
}); 
