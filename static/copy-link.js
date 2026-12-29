document.getElementById("copy").addEventListener("click", async () => {
  const status = document.getElementById("status");
  try {
    await navigator.clipboard.writeText(location.href);
    status.textContent = "Lien copié";
  } catch {
    status.textContent = "Échec de la copie";
  }
});
