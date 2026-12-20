# Checking the AI's marking

These tools test whether the AI's rubric scores can be trusted, by comparing
them with human marks on the essays already saved in `lab.db`.

- `rubric.md` is the marking scheme with a description of each score level.
  Humans and the AI both mark from it. Edit it freely.
- `compare_marks.py` exports essays for blind marking, can rescore them with
  the AI, and reports how well everyone agrees.

All output goes to `marking_out/`, which git ignores because it holds
participant writing.

## Steps

Run these from the repository folder, with the same Python you use for the app.

1. **Export blind marking sheets.**

   ```
   python marking/compare_marks.py export --db lab.db --markers A B
   ```

   This makes `marks_A.csv` and `marks_B.csv` (one per marker) and
   `answer_key.csv`. The sheets list the essays in a shuffled order without
   saying which stage each came from. Do not open the answer key until
   marking is done. Add `--n 30` to mark about 30 essays instead of all.

2. **Mark.** Each marker opens their sheet in Excel or Google Sheets, reads
   `rubric.md`, and fills in a 0 to 5 score in the four category columns for
   every essay. Mark separately, then save as CSV with the same name.

3. **Rescore with the AI (optional, needs Ollama running).**

   ```
   python marking/compare_marks.py rescore --runs 3
   ```

   This marks every exported essay three times with the new scheme, using the
   same neutral prompt for every stage and asking for evidence before each
   score. Averaging the runs smooths out random swings. Add
   `--model <name>` to try a different model, for example a larger one.

4. **Compare.**

   ```
   python marking/compare_marks.py compare
   ```

   This prints and saves `agreement_report.md`, which shows:

   - whether the two human markers agree with each other (if they do not,
     the marking scheme needs clearer level descriptions);
   - how closely the AI's study scores, and the rescored ones, match the
     human marks, per category;
   - the average score at each stage by humans and by the AI, which shows
     whether the AI was inflating the revision stage;
   - how much the AI's score for the same essay moves between runs.

## Reading the numbers

- **Within 1 point**: share of essays where the two scores differ by at most
  one point. Human markers usually reach 90% or more on a 0 to 5 scale.
- **Bias**: the average difference. Positive means the second marker in the
  heading marks higher.
- **Weighted kappa**: agreement that allows for chance and counts big
  disagreements more than small ones. 1 is perfect, 0 is chance. About 0.6
  or more is usually treated as acceptable for essay scoring.

With fewer than about 20 essays these numbers move a lot, so treat them as a
rough guide.
