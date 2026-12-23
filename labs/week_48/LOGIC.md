# Week 48 logic

The kit supports two interview rounds for forward deployed engineers (FDEs):
the open-ended customer case and the customer role-play.

- Cases (`cases.py`): six, each with a vague prompt, one fact for each of six
  topics (goal, people, money, process, data, limits), two twists, a trap and
  one good first version. In every case the customer asks for a solution that
  misses most of the problem. All names and numbers are fictional.
- Interviewer (`interviewer.py`): matches the start of words in a question
  against each fact's words, plus words common to all cases. The best match
  answers, or two facts when they tie. No match gets "What would you assume?".
  A statement that starts like a proposal before three topics are known is
  stopped, and the debrief says so.
- Lift data (`visits.py`): 1,500 second visits out of 6,000 call-outs. The true
  cause is in the note. The dropdown was left on its first entry, "diagnosis",
  for many. By dropdown, diagnosis is 64% and parts 24%. By note, parts are 56%
  and diagnosis 18%. In 588 of the 840 parts cases the call already named the
  fault. Counts are exact by construction; the seed only moves depots, order
  and the sample of 50.
- First versions: visits saved = visits that it can touch x the share that
  works (0.5, an assumption, equal for both). Pounds = visits x 180.
- Case rubric (`rubric.py`): seven areas, three checks each, 21 points. The
  first version must aim at the branch with the largest share x fixable share,
  or say why not. Ready needs 18 points, 2 in every area and no warning. Nearly
  needs 13 and at most one warning.
- Role-plays (`roleplay.py`): six scenarios of three turns. Each turn has
  exactly one 2-point reply and at least one 0-point reply. Five points with no
  0-point reply end well.
- Reply checker (`replies.py`): seven checks on the words of a written reply.
  The listener decides whether jargon counts.

The points and thresholds are this course's practice bar, not any company's
hiring standard.
