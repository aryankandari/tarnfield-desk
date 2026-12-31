document.querySelectorAll("[data-copy]").forEach(function (button) {
  button.addEventListener("click", async function () {
    const label = button.textContent;
    try { await navigator.clipboard.writeText(document.getElementById(button.dataset.copy).value); button.textContent = "Copied"; }
    catch (e) { button.textContent = "Couldn't copy"; }
    setTimeout(function () { button.textContent = label; }, 1500);
  });
});
document.querySelectorAll("[data-add-claim]").forEach(function (button) {
  button.addEventListener("click", function () {
    const rows = button.form.querySelectorAll(".claim"), last = rows[rows.length - 1], added = last.cloneNode(true);
    added.querySelectorAll("input").forEach(function (input) {
      input.value = "";
      input.name = input.name.replace(/\d+$/, function (n) { return Number(n) + 1; });
    });
    last.after(added);
  });
});
document.querySelectorAll("[data-submit-on-change]").forEach(function (select) {
  select.addEventListener("change", function () { select.form.submit(); });
});
document.querySelectorAll("[data-poll]").forEach(function (section) {
  setInterval(async function () {
    const answer = await fetch(section.dataset.poll);
    if (answer.ok && (await answer.json()).status !== "working") location.reload();
  }, 2000);
});
