from pathlib import Path

NEET_JS = Path(r"static\js\neet.js")

ENHANCEMENT_SNIPPET = """
// Seamless cross-subject Next -> (P45 -> C45 -> B90 = 180) and final question Submit prompt
if (typeof window !== "undefined" && window.NeetUI) {
  const SUBJECT_FLOW = ["Physics", "Chemistry", "Biology"];

  const origNext = window.NeetUI.nextQuestion ? window.NeetUI.nextQuestion.bind(window.NeetUI) : null;
  window.NeetUI.nextQuestion = function () {
    const ui = window.NeetUI;
    if (!ui || !Array.isArray(ui.questions)) {
      return origNext && origNext();
    }
    const subjQs = typeof ui.getSubjectQuestions === "function"
      ? ui.getSubjectQuestions(ui.currentSubject)
      : ui.questions;

    if (ui.currentIndex < subjQs.length - 1) {
      ui.currentIndex += 1;
      if (typeof ui.render === "function") ui.render();
      return;
    }

    const curSubjIdx = SUBJECT_FLOW.indexOf(ui.currentSubject);
    if (curSubjIdx !== -1 && curSubjIdx < SUBJECT_FLOW.length - 1) {
      const nextSubj = SUBJECT_FLOW[curSubjIdx + 1];
      if (typeof ui.switchSubject === "function") {
        ui.switchSubject(nextSubj);
        return;
      }
      ui.currentSubject = nextSubj;
      ui.currentIndex = 0;
      if (typeof ui.render === "function") ui.render();
      return;
    }

    // Reached final question of Biology (end of 180 questions)
    const banner = document.getElementById("neet-final-submit-bar");
    if (banner) {
      banner.style.display = "flex";
      banner.scrollIntoView({ behavior: "smooth", block: "nearest" });
    } else if (typeof ui.confirmSubmit === "function") {
      ui.confirmSubmit();
    } else if (typeof ui.submitExam === "function") {
      ui.submitExam();
    }
  };

  const origRender = window.NeetUI.render ? window.NeetUI.render.bind(window.NeetUI) : null;
  window.NeetUI.render = function () {
    if (origRender) origRender();
    const ui = window.NeetUI;
    if (!ui || !Array.isArray(ui.questions) || !ui.questions.length) return;

    const totalQs = ui.questions.length;
    const subjQs = typeof ui.getSubjectQuestions === "function"
      ? ui.getSubjectQuestions(ui.currentSubject)
      : ui.questions;
    const isLastOverall =
      ui.currentSubject === "Biology" && ui.currentIndex >= subjQs.length - 1;

    let bar = document.getElementById("neet-final-submit-bar");
    if (!bar) {
      bar = document.createElement("div");
      bar.id = "neet-final-submit-bar";
      bar.style.cssText =
        "margin-top:14px;padding:12px 16px;border-radius:10px;background:#ecfdf5;border:1px solid #10b981;display:none;align-items:center;justify-content:space-between;gap:12px;";
      bar.innerHTML = `
        <span style="font-weight:600;color:#065f46;">All ${totalQs} questions reached (P45 + C45 + B90). Ready to submit your 3-hour NEET exam?</span>
        <button type="button" onclick="NeetUI.submitExam ? NeetUI.submitExam() : document.querySelector('[onclick*=Submit]')?.click()" style="padding:8px 16px;border:none;border-radius:8px;background:#059669;color:#fff;font-weight:600;cursor:pointer;">Submit Final Exam</button>
      `;
      const container = document.querySelector(".question-card, #neet-question-area, main") || document.body;
      container.appendChild(bar);
    } else {
      bar.querySelector("span").textContent =
        `All ${totalQs} questions reached (P45 + C45 + B90). Ready to submit your 3-hour NEET exam?`;
    }
    bar.style.display = isLastOverall ? "flex" : "none";
  };
}
"""


def main():
    txt = NEET_JS.read_text(encoding="utf-8", errors="replace")
    marker = "// Seamless cross-subject Next -> (P45 -> C45 -> B90 = 180)"
    if marker not in txt:
        txt = txt + "\n" + ENHANCEMENT_SNIPPET.strip() + "\n"
        NEET_JS.write_text(txt, encoding="utf-8")
    print("UPDATED static\\js\\neet.js for 180-question flow (P45 -> C45 -> B90) and final Submit prompt.")


if __name__ == "__main__":
    main()