(() => {
  const form = document.querySelector("[data-form]");
  const button = document.querySelector("[data-submit]");
  const generateSearchQueriesButton = document.querySelector("[data-generate-search-queries]");
  const message = document.querySelector("[data-message]");

  if (!form || !button || !message) {
    return;
  }

  const defaultButtonText = button.textContent;
  const loadingButtonText = "Генерується...";
  const successMessage = "Файл згенеровано. Завантаження розпочато.";
  const fallbackErrorMessage = "Не вдалося згенерувати файл. Перевірте посилання або спробуйте інший товар.";
  const searchQueriesLoadingText = "Генеруються...";
  const searchQueriesSuccessMessage = "Пошукові запити згенеровано. Можна відредагувати їх перед XLSX.";
  const searchQueriesFallbackErrorMessage = "Не вдалося згенерувати пошукові запити. Перевірте посилання або спробуйте інший товар.";
  const replaceExistingSearchQueriesMessage = "Поточні пошукові запити буде замінено. Продовжити?";
  const maxSearchQueriesLength = Number(form.dataset.maxSearchQueriesLength || "1024");
  const maxSearchQueryWordLength = Number(form.dataset.maxSearchQueryWordLength || "50");
  const generateSearchQueriesUrl = form.dataset.generateSearchQueriesUrl || "/search-queries/generate";

  function showMessage(text, type) {
    message.textContent = text;
    message.classList.remove("is-hidden", "success", "error");
    message.classList.add(type);
    message.setAttribute("role", type === "error" ? "alert" : "status");
  }

  function hideMessage() {
    message.textContent = "";
    message.classList.add("is-hidden");
    message.classList.remove("success", "error");
    message.setAttribute("role", "status");
  }

  function filenameFromDisposition(disposition) {
    const fallback = "import-products.xlsx";
    if (!disposition) {
      return fallback;
    }
    const utf8Match = disposition.match(/filename\*=UTF-8''([^;]+)/i);
    if (utf8Match) {
      return decodeURIComponent(utf8Match[1].replace(/"/g, ""));
    }
    const match = disposition.match(/filename="?([^";]+)"?/i);
    return match ? match[1] : fallback;
  }

  function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  function normalizeTag(value) {
    return value.trim().replace(/\s+/g, " ");
  }

  function cleanWord(word) {
    return word.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, "");
  }

  function findTooLongWord(tag) {
    return tag
      .split(/\s+/)
      .map(cleanWord)
      .find((word) => word.length > maxSearchQueryWordLength);
  }

  function joinedTags(tags) {
    return tags.join(", ");
  }

  function parseInitialTags(value) {
    if (!value) {
      return [];
    }

    try {
      const parsed = JSON.parse(value);
      return Array.isArray(parsed)
        ? parsed.filter((item) => typeof item === "string").map(normalizeTag).filter(Boolean)
        : [];
    } catch (_error) {
      return [];
    }
  }

  function initTagsInput(container) {
    const list = container.querySelector("[data-tags-list]");
    const input = container.querySelector("[data-tags-control]");
    const hiddenInput = container.querySelector("[data-tags-value]");
    const lang = container.dataset.tagsLang;
    const errorId = container.dataset.tagsErrorTarget;
    const errorElement = errorId ? document.getElementById(errorId) : null;
    const counterElement = container
      .closest(".tags-field")
      ?.querySelector("[data-tags-counter]");

    if (!list || !input || !hiddenInput) {
      return;
    }

    let tags = [];

    function syncHiddenInput() {
      hiddenInput.value = JSON.stringify(tags);
    }

    function updateCounter(nextTags = tags) {
      if (!counterElement) {
        return;
      }

      counterElement.textContent = `${joinedTags(nextTags).length} / ${maxSearchQueriesLength}`;
    }

    function setError(text) {
      if (errorElement) {
        errorElement.textContent = text;
        errorElement.hidden = false;
      }

      container.classList.add("has-error");
      input.setAttribute("aria-invalid", "true");
    }

    function clearError() {
      if (errorElement) {
        errorElement.textContent = "";
        errorElement.hidden = true;
      }

      container.classList.remove("has-error");
      input.removeAttribute("aria-invalid");
    }

    function render() {
      list.innerHTML = "";

      tags.forEach((tag, index) => {
        const item = document.createElement("span");
        item.className = "tags-input__tag";

        const text = document.createElement("span");
        text.className = "tags-input__tag-text";
        text.textContent = tag;

        const removeButton = document.createElement("button");
        removeButton.type = "button";
        removeButton.className = "tags-input__remove";
        removeButton.setAttribute("aria-label", `Видалити тег: ${tag}`);
        removeButton.textContent = "×";
        removeButton.addEventListener("click", (event) => {
          event.stopPropagation();
          tags.splice(index, 1);
          clearError();
          render();
          input.focus();
        });

        item.append(text, removeButton);
        list.appendChild(item);
      });

      syncHiddenInput();
      updateCounter();
    }

    function addTag(value) {
      const tag = normalizeTag(value);

      if (!tag) {
        return;
      }

      const longWord = findTooLongWord(tag);

      if (longWord) {
        setError(`Слово "${longWord}" довше за ${maxSearchQueryWordLength} символів.`);
        return;
      }

      const exists = tags.some((item) => item.toLocaleLowerCase() === tag.toLocaleLowerCase());

      if (exists) {
        input.value = "";
        clearError();
        return;
      }

      const nextTags = [...tags, tag];

      if (joinedTags(nextTags).length > maxSearchQueriesLength) {
        setError(`Загальна довжина пошукових запитів перевищує ${maxSearchQueriesLength} символи.`);
        return;
      }

      tags = nextTags;
      input.value = "";
      clearError();
      render();
    }

    function addFromInput() {
      const parts = input.value.split(",").map(normalizeTag).filter(Boolean);
      parts.forEach(addTag);
      input.value = "";
    }

    tags = parseInitialTags(hiddenInput.value);
    render();

    container.addEventListener("click", () => {
      input.focus();
    });

    input.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === ",") {
        event.preventDefault();
        addFromInput();
        return;
      }

      if (event.key === "Backspace" && input.value === "" && tags.length > 0) {
        tags.pop();
        render();
      }
    });

    input.addEventListener("blur", () => {
      addFromInput();
    });

    input.addEventListener("input", () => {
      clearError();
    });

    input.addEventListener("paste", (event) => {
      const pasted = event.clipboardData.getData("text");

      if (!pasted.includes(",")) {
        return;
      }

      event.preventDefault();
      pasted.split(",").forEach(addTag);
    });

    form.addEventListener("reset-tags", () => {
      tags = [];
      input.value = "";
      clearError();
      render();
    });

    form.addEventListener("set-generated-tags", (event) => {
      if (!event.detail || event.detail.lang !== lang || !Array.isArray(event.detail.tags)) {
        return;
      }

      tags = [];
      input.value = "";
      clearError();
      event.detail.tags.forEach(addTag);
      render();
    });
  }

  document.querySelectorAll("[data-tags-input]").forEach(initTagsInput);

  function hasExistingSearchQueries() {
    return Array.from(form.querySelectorAll("[data-tags-value]"))
      .some((hiddenInput) => parseInitialTags(hiddenInput.value).length > 0);
  }

  function applyGeneratedSearchQueries(payload) {
    form.dispatchEvent(new CustomEvent("set-generated-tags", {
      detail: {
        lang: "uk",
        tags: payload.search_queries_uk || []
      }
    }));
    form.dispatchEvent(new CustomEvent("set-generated-tags", {
      detail: {
        lang: "ru",
        tags: payload.search_queries_ru || []
      }
    }));
  }

  function clearGeneratedFormFields() {
    form.elements.namedItem("product_url").value = "";
    form.elements.namedItem("color_id").value = "";
    form.elements.namedItem("import_price").value = "";
    form.elements.namedItem("position_title").value = "";
    form.elements.namedItem("position_title_ukr").value = "";
    form.dispatchEvent(new Event("reset-tags"));
  }

  if (generateSearchQueriesButton) {
    const defaultGenerateSearchQueriesText = generateSearchQueriesButton.textContent;

    generateSearchQueriesButton.addEventListener("click", async () => {
      hideMessage();

      if (hasExistingSearchQueries() && !confirm(replaceExistingSearchQueriesMessage)) {
        return;
      }

      const productUrl = form.elements.namedItem("product_url").value.trim();
      if (!productUrl) {
        showMessage("Вставте посилання на товар перед генерацією пошукових запитів.", "error");
        return;
      }

      generateSearchQueriesButton.disabled = true;
      generateSearchQueriesButton.textContent = searchQueriesLoadingText;

      try {
        const data = new FormData();
        data.append("product_url", productUrl);

        const response = await fetch(generateSearchQueriesUrl, {
          method: "POST",
          body: data,
          headers: {
            "X-Requested-With": "fetch"
          }
        });

        if (!response.ok) {
          let errorMessage = searchQueriesFallbackErrorMessage;
          try {
            const payload = await response.json();
            if (payload.error) {
              errorMessage = payload.error;
            }
          } catch (_error) {
            errorMessage = searchQueriesFallbackErrorMessage;
          }
          showMessage(errorMessage, "error");
          return;
        }

        applyGeneratedSearchQueries(await response.json());
        showMessage(searchQueriesSuccessMessage, "success");
      } catch (_error) {
        showMessage(searchQueriesFallbackErrorMessage, "error");
      } finally {
        generateSearchQueriesButton.disabled = false;
        generateSearchQueriesButton.textContent = defaultGenerateSearchQueriesText;
      }
    });
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    hideMessage();
    button.disabled = true;
    button.textContent = loadingButtonText;

    try {
      const response = await fetch(form.action, {
        method: form.method,
        body: new FormData(form),
        headers: {
          "X-Requested-With": "fetch"
        }
      });

      if (!response.ok) {
        let errorMessage = fallbackErrorMessage;
        try {
          const payload = await response.json();
          if (payload.error) {
            errorMessage = payload.error;
          }
        } catch (_error) {
          errorMessage = fallbackErrorMessage;
        }
        showMessage(errorMessage, "error");
        return;
      }

      const blob = await response.blob();
      const filename = filenameFromDisposition(response.headers.get("Content-Disposition"));
      downloadBlob(blob, filename);
      showMessage(successMessage, "success");
      clearGeneratedFormFields();
    } catch (_error) {
      showMessage(fallbackErrorMessage, "error");
    } finally {
      button.disabled = false;
      button.textContent = defaultButtonText;
    }
  });
})();
