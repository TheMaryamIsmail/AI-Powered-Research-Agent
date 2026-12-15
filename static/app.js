const wordCount = document.querySelector("#word-count");
const wordCountOutput = document.querySelector("#word-count-output");
const sharedWordCount = document.querySelector("#shared-word-count");
const model = document.querySelector("#model");
const sharedModel = document.querySelector("#shared-model");
const briefForm = document.querySelector("#brief-form");
const generateButton = document.querySelector("#generate-button");

if (wordCount) {
    wordCount.addEventListener("input", () => {
        wordCountOutput.value = `${wordCount.value} words`;
        sharedWordCount.value = wordCount.value;
    });
}

if (model) {
    model.addEventListener("input", () => {
        sharedModel.value = model.value;
    });
}

if (briefForm) {
    briefForm.addEventListener("submit", () => {
        generateButton.disabled = true;
        generateButton.querySelector("span").textContent = "Agents are collaborating...";
    });
}

document.querySelectorAll("[data-tab]").forEach((tab) => {
    tab.addEventListener("click", () => {
        document.querySelectorAll("[data-tab]").forEach((candidate) => {
            candidate.setAttribute("aria-selected", "false");
        });
        document.querySelectorAll(".tab-panel").forEach((panel) => {
            panel.hidden = true;
        });

        tab.setAttribute("aria-selected", "true");
        document.querySelector(`#${tab.dataset.tab}`).hidden = false;
    });
});

document.querySelectorAll("[data-download]").forEach((button) => {
    button.addEventListener("click", () => {
        const content = document.querySelector(`#${button.dataset.download}`).value;
        const blob = new Blob([content], { type: "text/markdown;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = button.dataset.download === "article" ? "article.md" : "final_report.md";
        link.click();
        URL.revokeObjectURL(url);
    });
});
