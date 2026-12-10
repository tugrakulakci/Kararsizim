const editor = document.querySelector("[data-option-editor]");

if (editor) {
  const rows = editor.querySelector("[data-option-rows]");
  const template = editor.querySelector("template");
  const addButton = editor.querySelector("[data-add-option]");
  const prefix = editor.dataset.optionPrefix;
  const totalForms = editor.querySelector(`[name="${prefix}-TOTAL_FORMS"]`);
  const minOptions = Number(editor.dataset.minOptions);
  const maxOptions = Number(editor.dataset.maxOptions);
  let nextId = rows.children.length;

  function syncRows() {
    [...rows.children].forEach((row, index) => {
      const number = index + 1;
      const removeButton = row.querySelector("[data-remove-option]");
      row.querySelector("input").name = `${prefix}-${index}-text`;
      row.querySelector("[data-option-number]").textContent = number;
      removeButton.hidden = index < minOptions;
      removeButton.setAttribute("aria-label", `${number}. seçeneği kaldır`);
    });
    totalForms.value = rows.children.length;
    addButton.disabled = rows.children.length >= maxOptions;
  }

  addButton.addEventListener("click", () => {
    if (rows.children.length >= maxOptions) return;

    const row = template.content.firstElementChild.cloneNode(true);
    const input = row.querySelector("input");
    input.id = input.id.replace("__prefix__", nextId);
    row.querySelector("label").htmlFor = input.id;
    nextId += 1;
    rows.append(row);
    syncRows();
    input.focus();
  });

  rows.addEventListener("click", (event) => {
    const removeButton = event.target.closest("[data-remove-option]");
    if (!removeButton || removeButton.hidden) return;

    const row = removeButton.closest("[data-option-row]");
    const focusRow = row.nextElementSibling ?? row.previousElementSibling;
    row.remove();
    syncRows();
    focusRow.querySelector("input").focus();
  });

  syncRows();
  addButton.hidden = false;
}
