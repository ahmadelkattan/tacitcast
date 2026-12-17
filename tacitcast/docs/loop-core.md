# What does it take to find useful forecasting context?

**[PWD6](#one-question-per-task-pwd6) required one question per Dr-CiK development task. With a colleague limited to the listener’s documents and filings held fixed, targeting lost once and tied 132 times.** The measured record, the code that checks, joins and acts on filed claims, was `StudyRecord`. Its later successor has only synthetic checks. The earlier headline combines passive listening and a privileged respondent. All 199 labelled Dr-CiK tasks are development data. “Locked” below describes the historical procedure. Of those 66 tasks, 32 also appeared on the design side of the earlier comparator. [Corrections and evidence](../public/pwd6/errata.md)

### Historical PWD4 result

**On 66 tasks held back from this study's tuning, the loop recovered 41.6% [−52, 84] of the supplied stack's gain (the improvement over TimesFM when a fixed forecasting stack is handed the benchmark's own evidence) with no question, and 87.1% [48, 108] after about one question a task put to a stand-in that held the task's labelled true documents.** That stand-in for the person is a strong model that holds the documents the benchmark labels as the task's true ones, so the second figure is not listening and does not show what a real person adds. After asking, the loop is not shown to differ from the supplied stack, and it scores below the supplied reader. With no question a gain is not shown, and two tasks written from one template of the benchmark carry 33 of the 41.6 points; scored on the other 64 tasks, against the stack's gain on those tasks, the figure is 12.4%. On the 133 tasks the rules were written on, the two figures were 103.8% and 80.4%.

**The loop's own code calls no language model. The test did.** A person's own assistant fills a form for each claim it reads and copies the text's words into it. Code reads the times and sizes. A record joins the claims, settles them by a count across texts, asks the person about what it cannot settle, and changes the paths of a pretrained forecaster (TimesFM). In these runs the assistant was a cheap model with our prompt that read every text, 34 calls a task, and the person was a strong model, one call a task. The earlier listener (PWD3), refitted on the unlocked tasks, recovered 41.4% [4, 66] on the same 66.

**Voting across texts carried over to the locked tasks.** The vote among texts is worth 44 points on the development tasks and 47 on the locked ones. Every other part of the record measured 3 to 38 points on the tasks it was built on, and between −1 and +4 on the locked ones. From round to round, in the pile of own texts, the no-question figure does not move and the after-asking figure falls twice. The locked losses of a point or more have seven causes, and six had already appeared during development.

**The split held out histories.** The benchmark uses templates. Of the 66 tasks, 42 share a subject with a development task. Earlier studies had scored all 66. Reports available before the split gave the answers to two tasks that account for 27 of the 41.6 no-question points. The stack's gain, which every share here divides by, sits in 9 of 28 blocks, and two blocks hold 62% of it. Of twenty frozen comparisons, five exclude zero at 95% and none does once twenty are allowed for.

**The draft for the 80 tasks with no public outcome changes two of them.** PWD3's changed none. Nothing was sent to anyone.

[Locked table](../public/pwd4/results/final/locked.json) · [Readings made after the scoring](../public/pwd4/results/final/after.json) · [Post-scoring diagnostics](../public/pwd4/results/final/review.json) · [Known issues and corrections](../public/pwd4/results/final/review.md) · [Development table](../public/pwd4/results/development.json) · [How to check it](../public/pwd4/README.md) · [What is still weak](#pwd4-what-is-still-weak) · [Fixes after the check set](#fixes-after-the-check-set) · [PWD3](#pwd3-the-listener-before-the-write-tool) · [PWD2](#pwd2-the-original-99-task-evaluation)

## PWD4. The locked check set, scored once

Dr-CiK, a public benchmark that pairs series with supporting text, has 199 labelled tasks in 85 blocks that share a history. [28 blocks](../public/pwd4/locked.json), 66 tasks, were set aside by a [seeded rule on task inputs](../public/pwd4/lock.py) before any other work. Every rule in the loop was written on the other 133. The loop, the harness, 36 arms and 20 paired comparisons were [frozen in a commit](../public/pwd4/frozen.json), and then the locked tasks were run. They were scored once, from an offline rerun of the kept model replies.

All figures are scaled CRPS over 100 paths a task, shown as a share of the gain the supplied stack makes over TimesFM alone (0.2902 to 0.2095 on these tasks): a ratio of summed gains, not a mean of per-task ratios. The paths are built from TimesFM 2.5's nine deciles by interpolation: they share ranks across the horizon and are not joint samples. The scorer is this repository's own, since the benchmark's is not public, and it caps a task's score at 5; no locked score reaches the cap. Intervals are 95%, from a paired bootstrap over blocks. With 28 blocks and a gain that sits in a few of them, intervals of this kind tend to be too narrow. They cover the draw of tasks only. Every model reply was drawn once, at temperature 0, which the provider does not make repeatable.

| World (which texts the assistant is shown) | What reaches the assistant | No question | After asking | Questions a task |
|---|---|---:|---:|---:|
| **Strict stream (primary)** | The task's own texts, minus those whose header carries a full date inside the forecast window or shortly after it: 32.8 a task | **41.6%** [−52, 84] | **87.1%** [48, 108] | 1.09 |
| Own texts as a pile | All of the task's own texts, true ones and look-alikes: 36.6 a task | 50.5% [−36, 92] | 84.8% [13, 110] | 1.23 |
| True texts only | The task's true texts and nothing else: 11.6 a task | 73.4% [34, 106] | 81.4% [13, 122] | 0.91 |
| Pooled search | Up to 18 texts that PWD3's search returns from the corpus of 10,342 | 63.9% [19, 103] | 96.2% [72, 121] | 1.08 |

| On the same 66 tasks | Share of the stack's gain |
|---|---:|
| TimesFM, history only (0.2902) | 0% |
| Supplied evidence, forecast stack (0.2095) | 100% |
| Supplied evidence, reader (0.1987) | 113.4% [101, 139] |
| PWD3 open search, stopped by its own rule | −71.9% [−452, 25] |
| PWD3 listener on the pooled search, refitted on unlocked tasks | 41.4% [4, 66] |
| PWD3 reader given only the true texts, refitted | 49.3% [3, 79] |

The strict stream drops a text only when a line near its top, labelled as the text's date, gives a full date inside the forecast window or shortly after it. 66% of the texts that reach the assistant in it carry no such date. It removes 12.2% of the look-alike texts and 6.4% of the true ones, so it says a little about which is which.

![Every world on the locked check set beside its development figure](../public/pwd4/figures/worlds.svg)

The primary world and the headline (the strict stream after two asking rounds, with the no-question figure beside it) were fixed before the freeze. The study plan called the true-texts world with no question the **fair ceiling**: our own reader with every true raw text and nothing else. It is a reference and not a ceiling, because asking goes past it. Against it the primary world stands at 118.8% [64, 208] after asking and 56.7% [−78, 125] with no question. Those two intervals leave out 44 of 10,000 bootstrap draws in which that reference gained nothing.

### What the check set is, and what it is not

**Held back from this study's tuning, not unseen.** Earlier studies had scored every labelled task. Their results were known before the split. Three locked tasks are described in the PWD3 and PWD2 text further down this page: task 189 with its drift rate and its scores (it is the task PWD3's report walks through), task 174 with the hour its series stops, and task 198 as a repair that did harm. The locked run applied that drift rate on task 189 and a stop from that hour on task 174. The two are worth 21.1 and 6.0 of the 41.6 no-question points. Without the three tasks the primary world stands at 19.2% with no question and 75.1% after asking, and PWD3's listener at 29.8%. The loop's code holds no value of any task, and its rule for a drift was written on three development tasks. Whether knowing those answers shaped a rule is not something a reader can check. Two smaller slips are also on record: while learning file formats, the published counts of tasks 42 to 48 and the published scores of task 42 were printed. No series, text or label was shown, and nothing was decided from them.

**Histories are held out. Scenarios are not.** No locked task shares its readings with a development task. The benchmark writes its tasks from templates, though, so the same place and the same kind of event sit on both sides. 42 of the 66 locked tasks have a subject that also names a development task, and those 42 hold 93 of every 100 points of the stack's gain. For 44 of the 66, at least nine tenths of the wording of the supplied evidence, with names, numbers and dates blanked, is also in one development task's evidence. Locked task 189 and development task 193 are a growing error on the same named sensor, and locked 190 shares its sensor with development 191 and 192. Locked 123 and development 122 are both heat waves in the same city, with other hours and another multiple. So the check set tests whether the rules carry over to new readings and new numbers in kinds of scenario the rules had already met. It does not test a new kind of text.

**One template carries the no-question figure.** Five labelled tasks have a correction that is a growing error with a stated rate: 191, 192 and 193 in development, 189 and 190 locked. The form has a kind for it, and the record lets a stated rate stand against any number of plainer texts. Both were written on the three development tasks.

| Primary world, no question | Development | Locked |
|---|---:|---:|
| All tasks | 80.4% | 41.6% |
| Without the tasks of that template | 71.0% | 12.4% (gain +0.0069 [−0.0318, +0.0406]) |
| PWD3's listener, without the tasks of that template | | 30.4% |
| Without the two blocks that hold most of the stack's gain | | 0.3% |

After asking, the last two locked figures are 80.7% without the template and 69.3% without the two blocks. Outside one template, the loop with no question fell from 71% on the tasks its rules were written on to 12% on the others.

**The gain being shared out is concentrated.** On 41 of the 66 tasks the supplied stack changes nothing, and on 6 it is worse than TimesFM. Its gain sits in 9 of 28 blocks. Two blocks hold 62% of it and four hold 88%. One of the two is five tasks that share a history and score alike (0.4203 without context, 0.0374 with the stack). About 10 of the loop's points, with or without asking, come from tasks where the stack gains nothing. The loop's own gain is as concentrated: after asking, two blocks carry 60.8 of its 87.1 points.

**The pooled search was outside the lock.** It draws on one corpus for every task. In the development runs of the pooled world, 298 of 2,321 arrivals were texts that belong only to locked tasks (232 distinct texts, in 74 of the 133 tasks' lists), and 15 belonged only to the 80 unscored tasks. The assistant read them. The record built 15 events on them and applied none. No locked series, label or score was read, and no rule cites such a text, but round 8's verdict used the pooled world's figure. On the locked side 285 of 1,166 arrivals are development-only texts, which is what a shared corpus gives in use.

**The order of lock, freeze and scoring has no external timestamp.** Nothing was pushed before scoring. A rebase onto `main` on 14 December at 00:01 rewrote the committer dates of the first nine commits. The lock's author date is 13 December 21:46, and no published branch includes the pre-rebase lock. The freeze commit follows a large commit of the loop by 16 seconds. Only a post-scoring copy of the predictions is available here.

### The frozen comparisons

Nine of the twenty, as gains in scaled CRPS (positive is better):

| Comparison | Gain | Interval |
|---|---:|---|
| Primary after asking, against TimesFM | +0.0703 | [+0.0123, +0.1288] |
| Primary with no question, against TimesFM | +0.0335 | [−0.0170, +0.0843] |
| Primary after asking, against the supplied stack | −0.0104 | [−0.0273, +0.0061] |
| What asking adds in the primary world | +0.0367 | [+0.0064, +0.0699] |
| What look-alike texts cost with no question (pile against true texts) | −0.0185 | [−0.0532, +0.0109] |
| New loop against PWD3's listener on the same pooled search, no question | +0.0182 | [−0.0105, +0.0459] |
| New loop on the pooled search against open search, no question | +0.1096 | [+0.0136, +0.2606] |
| New loop against PWD3's reader on the same true texts, no question | +0.0194 | [+0.0022, +0.0359] |
| Other model family as the assistant against the plain one, after asking | −0.0271 | [−0.0549, −0.0001] |

Of these nine, four have an interval that includes zero and one goes against the loop. With no question the loop is not shown to beat TimesFM. On the same search it is not shown to beat PWD3's listener. An interval that includes zero is not a finding of no difference: the one against the supplied stack runs from 34% of the stack's gain below the stack to 8% above it. Three fifths of the win over open search is one task, on which open search scores 4.52 and the loop changes nothing. The other eleven comparisons are in the [table](../public/pwd4/results/final/locked.json).

**Twenty comparisons, two of them named in advance.** The headline pair, the primary world after asking and with no question, was fixed before the freeze. The other eighteen comparisons were frozen too, and none is adjusted for there being twenty. Five of the twenty exclude zero at 95%. At 99.75%, the level that allows for twenty, [none does](../public/pwd4/results/final/review.json), and the headline comparison against TimesFM becomes [−0.0091, +0.1579]. The other family's interval ends at −0.0001 and includes zero under 17 of 50 other bootstrap seeds. One of the twenty is empty: after asking, the strong assistant and the plain one give the same score on all 22 tasks. Read the eighteen as descriptions.

**Against the supplied reader.** This was not a frozen comparison. After asking, the primary world is worse than the supplied reader by 0.0212 [0.0066, 0.0367], and recovers 76.8% of its gain. With no question it recovers 36.7%.

### What "after asking" means here

The record puts at most two questions a round to a stand-in for the person. The stand-in is a strong model that is given the documents the benchmark labels as the task's supporting ones, and nothing else. It is told to answer from them in one to three sentences, to begin with Yes or No when asked whether something is right, and after a No to say what does happen: what changes, from when until when, and by how much. That is an oracle built from the benchmark's labels. It is not a person, and it does not show what a real person knows, forgets or gets wrong.

* **An answer is a second and stronger reading of true documents.** 37 of the 72 questions ask what does happen. 40 of the 72 answers begin with No and 27 with Yes. Of the 68 answers that were passed on, 47 carry two or more of the kind, the end and the size. A question names one field of one claim. The answer often restates the whole event.
* **Where the 45.5 points come from.** Asking the respondent with labelled supporting documents helped 14 tasks by 57.7 points and hurt 6 by 12.1. 19.8 of the points only undo a loss the record had made with no question, on four tasks. 33.7 come from ten tasks the record had not changed at all. The second asking round added nothing: 87.2% after one round, 87.1% after two.
* **The person's documents are not shown to be written in time.** In the strict stream the stand-in holds 718 of the task's 767 true documents. 595 of them carry no date in a header and are kept for that reason. 82 are dated before the forecast starts, 40 are dated to the day it starts in, and one is dated far from the series. On 25 of the 66 tasks no document of the person has a date. Some undated documents describe the forecast window in the past tense, and the worked example [below](#how-the-pwd4-loop-works) is one. The strict stream removes hindsight that announces its own date and no other.
* **In the pooled world a question also fetches.** The person holds every true text, and the search returned 370 of the 767. Asking lifts that world from 63.9% to 96.2%.
* **No control separates the question from the oracle.** A run in which the stand-in is asked one general question with no record behind it was not made. How much of the gain needs the record's question is not known.

In PWD3 a question brought back a whole document and 277 of 329 replies failed; here 68 of 72 answers were filed.

## What held and what did not

![Share of the stack's gain by round, on the development tasks and on the locked check set](../public/pwd4/figures/rounds.svg)

**The curve by round.** Each round is the final code run with that round's switches, in the pile of own texts. With no question the locked figure is 50.5% in every round. After asking it is 97.9% in rounds 2 and 3, 91.2% in rounds 4 and 5, and 84.8% in rounds 6 and 7. The first step down is one task (−6.7 points). The second is three tasks (−7.2, −0.6 and +1.4). On the development tasks the same two steps were −3.8 points (known then, and accepted for the second test's sake) and +9.7 points. Rounds 3 to 7 added nothing to this benchmark that a held-back task confirms. What they have to show is on the [second tests](#second-tests), which were also developed on.

**What each part is worth.** The primary world with no question, one part switched off at a time, in points of the stack's gain:

| Part of the record | Development | Locked |
|---|---:|---:|
| The vote among texts | 44.1 | **46.6** |
| The check that a text is about this series | 38.0 | 3.9 |
| Tests of a claim against the past readings | 19.1 | −1.1 |
| A second text before one text's claim is applied | 18.0 | −0.3 |
| The assistant's own resolved date as a tie-breaker | 12.8 | 0.0 |
| The rule for events that happen once | 3.4 | 0.0 |
| The readings as tie-breaker between claims about the past | 3.4 | 0.0 |
| *Not the default:* two texts before past readings are called faulty | +2.3 | +1.9 |
| *Not the default:* a wider band for what counts as unusual | −1.2 | +4.1 |
| *Not the default:* a fill that follows the series' own shape | +0.2 | −0.2 |

Each of the lower rows of the first seven was written to fix named development tasks, and its development figure is the size of those tasks. An ablation on the tasks a part was built on measures the fault it fixed there. It says little about the part's worth elsewhere. The third row tests an ongoing change against the latest readings and places the edges of a stated fault. It cannot reject a fault. The last three rows are variants that were run and not adopted; the first of them would have been better on both sets.

**The vote suits how this benchmark is built.** A task has about 12 supporting documents that agree and 25 look-alikes of several kinds. In such a pile the majority is right by construction. The vote's 46.6 locked points are mostly eight tasks: six gain 54 points (21.7, 15.4, 7.9, 4.1, 3.0 and 1.5) and two lose 3.3 each. It is a second draw from the same generator, and it says nothing about text in which the wrong claim is the common one.

**Gains and losses.** In the primary world with no question the record changed 28 locked tasks: 15 for the better and 13 for the worse. Four of the 13 lost less than a tenth of a point, and five lost a point or more.

| Primary world, no question | Development | Locked |
|---|---:|---:|
| Gains, in points of the stack's gain | 85.1 | 66.6 |
| Losses | −4.6 | −25.0 |
| Share of the net gain carried by the three largest tasks | 43% | 97% |
| The figure with any one task left out | 77% to 83% | 26% to 58% |
| The figure with any one block left out | | 20% to 58% |
| After asking: gains, losses | 106.2, −2.4 | 96.5, −9.4 |
| After asking, with any one block left out | | 75% to 91% |

The loop found somewhat fewer of the gains on the held-back tasks and five times the losses. Not all of the drop is fitting. The two sets differ in what they hold: PWD3's listener, held fixed in this study, rose from 26.8% to 41.4%.

**The predictions.** The study reports that these predictions predate the freeze. The list in [`after.py`](../public/pwd4/after.py) was committed after scoring, so the repository cannot establish that order.

| Share of the stack's gain | Development | Predicted for locked | Locked |
|---|---:|---:|---:|
| Own texts, no question | 81.7% | 55% (40 to 70) | 50.5% |
| Own texts, after asking | 112.2% | 85% (65 to 100) | 84.8% |
| Strict stream, no question | 80.4% | 53% (38 to 68) | 41.6% |
| Strict stream, after asking | 103.8% | 78% (60 to 95) | 87.1% |
| True texts, no question | 89.9% | 65% (50 to 80) | 73.4% |
| PWD3's listener, refitted | 26.8% | 22% (10 to 32) | **41.4%**, outside the range |
| Questions a task | 1.1 to 1.2 | 1.0 to 1.3 | 1.09 |

The loop's drop was expected and about the expected size. PWD3's listener did better here than on the development tasks, which was not expected. The development figure in its row is PWD3's cross-validated one; the locked figure is a refit on the unlocked tasks.

Every arm in these tables was frozen before the scoring. The arithmetic on them (differences between arms, sums of gains and losses, one task left out) was chosen after the scores were known, in [`after.py`](../public/pwd4/after.py) and in [`review.py`](../public/pwd4/review.py). It describes the result and tests nothing.

### The largest single-task losses

Seven causes account for the locked tasks that lost a point or more. Each is [reproduced on a made-up series](../tests/test_pwd4_known_faults.py) by a test that passes today and pins what the record does. The 16 requested behaviors were expected failures in PWD4. They now run against [PWD5](../tests/test_pwd5_pins.py). The PWD4 loop was left as scored.

| What fails | Where it showed | Cost on the locked set |
|---|---|---:|
| **A gradual change has no place on the form.** Texts that say something eases, tapers or slows to a stop are filed as the nearest step, and code applies a step | Two true texts describe a ship slowing steadily to rest. Filed as a stop from the first forecast reading | −15.0 points with no question, primary world |
| **A missing field is borrowed from a text that never made the claim.** The record does not ask whether the text a missing end comes from agrees with the claim | The stop above had no end. A third text, which says the speed *stays well above zero* for the next 100 seconds, supplied the 100 seconds | the same task |
| **Texts that disagree about the kind are settled by a count.** Each of them, whatever it states, then counts as support for the kind that wins | Texts say flow falls to forty percent, and more of them call the road sealed off. The count went to a stop. The person corrected it to forty percent, which is the reference change and is itself worse than TimesFM on this task | −3.0 with no question, −0.9 after asking |
| **An answer that is neither a plain yes nor a plain no is misread.** The stand-in often answers "No." and then restates the claim with one detail sharper, or corrects one field, as its prompt tells it to | "No. It was exactly 5 times the normal amount, not higher than that." The record withdrew a change it had right. With the other model family as the assistant, "No. The error stops growing at …" was filed as the series stopping, and a correction of one window was applied to the window the person had rejected | −7.2 after asking. With the other family: −41.0 points on three tasks |
| **Mending a long stretch of stated bad readings can hurt.** The claims are true and read correctly. Replacing a fifth to a half of the history removes structure the forecaster was using | Three tasks. The supplied stack loses on two of them as well | −2.3 and −1.4 with no question, −4.1 after asking |
| **One text is enough to call past readings faulty.** A forward claim waits for a second text. A fault in the past does not, and the readings are not used to test it | One text's three-day fault was applied and was false | −1.9 with no question |
| **"Back to normal" is treated as an event.** A statement that the series returns to its usual level says that nothing changes. The form cannot say so | "Sales return to the normal 45 to 55 units" became a level of 45 for 100 days | −6.7 after asking, in the pile of own texts, from round 4 on |

**Six of the seven are not new.** They occurred in development, most in rounds 1 and 2. In each instance the specific case was fixed, or the class was counted on the development tasks and judged rare. The borrowed field is the clearest. Round 1 found a kind borrowed from an unrelated text and let only a text with no time of its own lend a piece. The lender on the locked task is exactly such a text. A class of fault seen once on 133 tasks is not rare, and the rule written for the one case seen does not cover it. The seventh, the count between kinds, is the vote working as designed.

### Assistants and people

The loop does not control the assistant. Every stand-in here is a model called through OpenRouter with JSON output: `deepseek-v4-flash` (cheap), `deepseek-v4-pro-0813` (strong) and `qwen3.8-flash` (the other family). The tool is shown to the model as JSON in the message and its calls come back as JSON; no model's native tool calling was used. Whether these models saw the benchmark in training was not checked. The primary world was run with four prompts or models, and with the strong model on a seeded third of the tasks.

| Assistant | No question | After asking |
|---|---:|---:|
| Plain prompt, cheap model (the default) | 41.6% | 87.1% |
| Terse prompt | 23.9% | 71.3% |
| Eager prompt | 40.7% | 92.6% |
| Another model family | 32.3% | **53.6%** |
| Strong model, 22 tasks | 68.3% | 118.3% |
| Plain prompt on the same 22 tasks | 76.8% | 118.3% |

The other family's loss after asking is the fourth cause above: it files the person's restatement as a new claim of another kind, and the record then withdraws a claim it had right. It loses 41.0 points on those three tasks and 0.9 on three more, and gains 8.4 on four, a net 33.6 points, or 38.5% of the primary gain. Its interval barely excludes zero, as said above. The default assistant and the careful stand-in are of one model family, so part of this loss may be a mismatch with the stand-in's way of answering and not with the tool. On a development sample of 45 tasks the same family had the highest figures of four assistants (91.5% with no question, 111.9% after asking). The strong assistant differs from the plain one on 3 of 22 tasks with no question and on none after asking, so on that third the answers decide the result whatever the assistant was.

| Person stand-in | Development, after asking | Locked, after asking | What asking adds, locked |
|---|---:|---:|---|
| Careful (strong model, the task's true documents) | 103.8% | 87.1% | +0.0367 [+0.0064, +0.0699] |
| Silent on 30% of questions (20 of 72 here) | 97.5% | 88.6% | +0.0379 [+0.0018, +0.0793] |
| Careless (the cheap model) | 63.3% | 85.0% | +0.0350 [−0.0022, +0.0760] |
| Confused (told to answer 20% from look-alike papers; 11 of 72 here) | 27.8% | 87.1% | +0.0367 [−0.0005, +0.0789] |

On the development tasks an unreliable person cost more than asking gained, and that reopened the rounds. Round 8 tried two rules against it and kept neither. On the locked set the unreliable stand-ins end within 2.1 points of the careful one, by moves that offset and not by doing no harm. The confused one lost 5.0 and 2.3 points on two tasks and gained 7.2 on the task where the careful one's answer was misread. The careless one lost 12.5 on three tasks and gained 11.3 on two. With a careless or a confused person, the gain from asking has an interval that includes zero. Neither of round 8's rules would have helped (86.4% and 76.5% against 87.1%). We cannot say how much a wrong answer costs in general: the development figure of 27.8% is itself a floor on the damage, because one task there scored at the cap. An answer is taken with twice a text's weight, so a yes on a claim one text makes is enough to apply it. Every stand-in is told to give exact dates, clock times, lengths and numbers. None is vague, rounds a number, gives a range or answers about another event, as people do.

## PWD4 round 0. What was measured before anything changed

**The gap split.** For each change the supplied reader applied, annotators proposed verbatim witnesses in the task's supporting raw texts, and [code counted a field](../public/pwd4/gap.py) only when it found the quote in the named document and the reference value in the quote. Claude Haiku supplied the [annotations](../public/pwd4/annotations/README.md). A "reference change" is an operation of the repository's own reader on the supplied evidence. It is the best reading we have and not a ground truth: on one locked task the reference change is itself worse than TimesFM. The 57 changes on the development tasks were split in round 0. The 28 on the locked tasks were split after the scoring; the command refuses to run before it.

| Reference changes | Development (57 on 51 tasks) | Locked (28 on 27 tasks) |
|---|---:|---:|
| Start stated in the raw texts | 57 | 27 |
| … as one machine-format timestamp | 21 | 11 |
| … as a date and clock time in words | 29 | 12 |
| … date and clock time in different places | 7 | 4 |
| End or length stated (54 and 26 need one) | 54 | 26 |
| Size stated (25 and 15 need one) | 25 | 15 |
| Every field stated in one single document | 31 | 14 |
| Needs facts joined across documents | 26 | 13 |

84 of 85 reference changes are fully stated in the raw texts. The other one states its end and its length, and the start has to be worked out from them. So none of the gap was out of reach from raw text. It was reading, checking and joining. Only 32 of 85 starts are written in the format PWD3's time check demanded. "Stated" is necessary and not sufficient: the annotators knew the answer, and a reader that does not must still pick the right sentence among look-alikes.

**The fair ceiling, first version.** PWD3's reader, given every true raw text of a task and nothing else, recovered **22.8%** of the stack's gain on the development tasks (0.3106, gain 0.0163 [−0.0063, 0.0393]). The prediction written before the run was 30 to 40%. Its own search run, which read eighteen texts with look-alikes among them, had recovered 26.8%. Finding the texts was never the limit for that reader.

**The harshness audit.** How Dr-CiK's own setups receive context, against PWD3's loop.

| Step | Dr-CiK's own setups | PWD3 | PWD3 was | Kind | PWD4 |
|---|---|---|---|---|---|
| How context arrives | Best conditions hand over one short, distilled, all-true text. Research agents search one pooled corpus | Searched the pooled corpus, read at most 18 texts | The same as their agents; harsher than their best conditions and than real use | Accidental | The write-tool channel is the main world. The pooled search is still reported |
| What an answer looks like | No asking | A whole document, re-read by the same reader. 277 of 329 replies failed | Harsher | Accidental | One question about one open field, answered in words by a model that holds the true documents. Easier than a person |
| May the LLM write numbers into the forecast | Yes | No. Code checks each field against a quote and executes | Harsher | Principled: every number is traceable | Kept in part. Code computes every number from words in a note. The loop no longer holds the text, so it cannot check that the words are in it. In an [audit of 45 tasks](../public/pwd4/results/audit-plain-cheap-own.json), 90% of start phrases, 94% of end phrases and 98% of size phrases were found word for word |
| Times | Free | A machine-format timestamp in the cited text | Harsher | Accidental: it tests format | Code reads the copied words with a calendar |
| Sizes | Any size the LLM writes | Only a stated size. An event with no size was dropped whole | Harsher | Principled for stated sizes | Stated sizes only. A missing size is a question |
| Units and scale | Free | Applied with no check | Easier, wrongly | Accidental | A level or a multiple must leave the series on its own scale |
| Fitting on the benchmark | None | A verifier and thresholds cross-validated on it | Easier | Stated | No statistical fit. 30 switches and their thresholds were set by hand on 133 tasks, over about 190 scored development runs, and checked once on 66 |

**Against the paper's own agents.** Read from the paper's HTML, version 2. On all 279 tasks ([Table 2](https://arxiv.org/html/2605.27904v2)), its agent forecaster (MoiraiAgent) scores 0.357 with no context and 0.228 with the original context. Four of five research agents make it worse (0.421 to 0.548), and the fifth, Codex, brings it to 0.322. On the 199 tasks this study uses (Table 13) the same three figures are 0.356, 0.220 and 0.325, so the best pair in that table recovers 23% of that forecaster's own gain. PWD3's 31.4% and the pooled-search row above (63.9% with no question, with an interval down to 19%) are numerically above that and are not a like-for-like win. The forecaster, the reference, the scorer and its paths, the reading budget and the fitting all differ. The paper's agents had to find their documents by search ([section 4 and Table 4](https://arxiv.org/html/2605.27904v2#S4.SS1) describe a shared pool of 10,342 documents), and so did the pooled row here, with PWD3's search; the other worlds on this page were handed the task's own texts.

## PWD4 rounds

Each round specified candidate changes, a prediction and a retention rule. Only candidates that passed an initial screen went on to paid tests. The predictions were often wrong, and the table says where. The last column is what the locked set later showed, where an arm exists for it.

| Round | What it tried | Predicted | Got (development) | Second test | Verdict then | Locked set |
|---|---|---|---|---|---|---|
| 1 | The write tool, times and sizes read by code, a record that joins and votes | True texts ≥ 50%, own texts ≥ 40%, at most 4 tasks worse | 86.4% and 78.3%; 18 tasks worse in the pile | Time set | Kept. The harm bar was missed | Own texts 50.5%. The vote is worth 46.6 points |
| 2 | Ask the questions the record already holds; confirm before acting | Own ≥ 90% after asking, at most 3 tasks worse than before asking | 105.4%; 6 worse | (later: answers set) | Kept, harm bar missed | 97.9% after asking, the highest of any round |
| 2 | Fill masked stretches with the series' own shape; the forecaster as a witness; two texts for a past fault | Own +1 to +3 points | No gain in any of the three, in runs that were not kept. As switches of the final code in the primary world: the fill +0.2, two texts for a fault +2.3 | | Dropped, three attempts | Seasonal fill −0.2. Two texts for a fault +1.9 |
| 3 | Leave one-off past events that the readings show out of what the forecaster learns from | True ≥ 91% with no question | 89.9% (86.4% before) | Retail stockouts: −2.0% error on in-stock days | Kept. Every size prediction was too high | Worth 0.0 |
| 3 | Estimate sizes that are not stated | (screened) | Negative on every "higher" claim | | Dropped before any build | |
| 3 | Five assistants on 45 tasks | Within 10 points of each other | 42% to 78% with no question | | The loop's intake was dropping one assistant's notes | 24% to 42% with no question, 54% to 93% after asking |
| 4 | Read every shape of tool call; lasting and run-together times; shares | Other family ≥ 62% of the supplied reader's gain | 97% of it (was 44%), which is 91.5% of the stack's gain (was 41.8%) | Company chat: all three fields right 59% → 77% | Kept, as correctness | −6.7 after asking, one task |
| 5 | Take from an answer what it restates | +4 to +5 points for three assistants | +4.4 for the other family, +0.25 for the strong model, 0 for the other three | Unit tests | Kept as correctness. The diagnosis was wrong | 0.0 |
| 5 | Half-belief in a claim on one text | Both worlds +1 point | +1.9 and +4.5 (the first was +0.9 when the round ran); the pile's gain is one lucky task | Retail claims: wins at reliability 0.5 and 0.75, loses at 0.25 | Not the default. A labelled arm | −1.3 with no question, −0.7 after asking |
| 6 | An answer tool whose reply has parts | Both worlds +2 after asking; answers set ≥ 80% | With the next two rows: +9.7 in the pile and +8.7 on true texts, after asking; 99.6% against 84.6% | Answers set | Kept | −6.4 after asking, with the next two rows |
| 6 | The readings break ties between texts about the past | Own +2 with no question | +3.4 | Retail ties: true day chosen in 34 to 40% of ties, wrong claim in at most 0.4% | Kept | Worth 0.0 |
| 6 | Wary of single-text fault claims after a denial | No run down 0.5 | Inside the +9.7 above. The run that measured it alone, a small gain, was not kept | none | Kept, benchmark only | |
| 6 | Ask "when?" | No run down 0.5 | Plain assistant: the pile unchanged, true texts +3.6 after asking. On the terse and the eager samples it fell by more than the rule allowed, in runs that were not kept | | Not the default. A labelled arm | No task changed |
| 7 | Put a dated claim a text only calls possible to the person | Company: 10 of 13 lost reports reachable; no benchmark run down 0.5 | First version: two benchmark runs fell by more than the rule allowed, in runs that were not kept. Second version, which wants a start and an end of the claim's own: 13 of 13, and no benchmark run changed | Company chat | Second version kept | No task changed |
| 7 | A third version of the note tool | Company: 5 more reports right | +4 on one assistant, +11 on another, more notes on quiet turns for the second | Company chat only | Not adopted | Not run |
| 8 | Do not put agreed claims to the person | Unreliable people cost less; the careful one loses under 1 point | Primary world: unreliable +24 and +59, careful +0.6. Careful −9.3 in the pile and −16.2 on the pooled search | | Dropped | −10.6 |
| 8 | A bare "no" does not remove a claim that texts agree on | The same, and no loss on retail when the person errs up to 1 time in 10 | Primary world: unreliable +23 and +59, careful +0.8. Retail: loses whenever the person is right more than 5 times in 6 | Retail replies | Dropped | −0.8 |

Each round's main runs, rerun with the final code, give the per-task scores that the round committed, with five exceptions caused by later reading fixes: two tasks in round 1, by at most 0.002; the confused-person arm of round 2 (75.0% then, 76.6% now); half-belief in round 5 (79.2%, 80.2%); two ablations, by 0.2 points; and the careless-person arm of round 7, which was 10.8% until a size written "300% (3x)" stopped being applied as a multiple of 300, and is 63.3% now. That last fix was made after the 10.8% was seen. The sample figures of rounds 3 and 4 were first written as shares of the supplied reader's gain; the table gives shares of the stack's gain, like every other figure here.

The table lists what each round kept or dropped. It does not list every look: the study scored about 190 development runs, counting each round's versions and screens, and 85 are published and replayed. Where the table says a run was not kept, the variant was dropped before it was given a name in the study, so no command here rewrites its figure and the table gives none. A score seen on the way to a rule is a choice made after seeing scores, and the locked set is the only check on that.

Rounds stopped after round 7 on a judgement (the ideas left were weak on this data) and were reopened once, for round 8, when the person arms showed how much an unreliable person costs. Round 8 kept nothing. The study's limit of ten rounds was not reached.

## How the PWD4 loop works

The loop makes **no model call** of its own. In real use a person's own assistant notices context in conversation and passes it on. The loop does not control that assistant. It controls a tool's name, description and fields, a card that says what each tracked series still needs, and what it does with what arrives. Everything it receives was written by a model it cannot check.

1. **A card for each series.** Its name, its description, the span of its readings and of the forecast, four kinds of thing that are wanted, and the questions still open. The [card](../loop/form.py) is built from the series alone. The four kinds were chosen with the benchmark's kinds of event in view.
2. **The write tool.** One call for each claim. The assistant is asked to copy words and to work out as little as possible: the subject as the text names it, the words for the claim, its start, end, length and size, and the text's own date. Five fields are its own judgement and code acts on them: the kind of event (the series stops, runs higher or lower, sits at a stated level, its past readings are wrong, or they carry a growing error), whether it happened, is scheduled, is only possible or was cancelled, what the size measures (a multiple of usual, a percent of usual, a level), and its own reading of the start and of the end as timestamps. Three more fields are asked for and never read. The loop fills in what code already knows: the series, its units and its clock.
3. **Code reads the words.** [`when.py`](../loop/when.py) reads dates, clock times, ranges, lengths, holidays, relative days and run-together forms, and places them on the series' clock, with the end tick included or not as the words say. [`amount.py`](../loop/amount.py) reads sizes. A level or a multiple that would take the series off its own scale is refused. Every number in a forecast change is computed by code from words in a note. The loop does not hold the text, so it cannot check that the words are in it, and what a number measures is the assistant's label. The assistant's own reading of a date is used only to choose between readings the words allow; it placed an applied event on 4 locked tasks and 6 development tasks.
4. **The record.** [`ledger.py`](../loop/ledger.py) sets a note aside, with a reason, when it is about another subject or another period, or is not stated as happening. It joins the notes that start in the same tick of the series, apart for the forecast window and for past readings, and settles the kind, the end and the size of each group by a count across texts. A text that gives no time, or names only the day, can supply a missing kind, end or size. Support is counted for the group and not for the claim: a text that states another kind for the same start still adds to it, and a text that names only the day adds half. A forward change needs a support of two. A stated fault in past readings stands on one text; the readings are used to place its edges and not to test it. A real one-off event in the past that the readings show is left out of what the forecaster learns from. When texts tie about the past, the one the readings show stands. What counts as one text is the caller's choice of an id: the record does not know who wrote a text, so a report passed on by a second voice is a second text.
5. **Asking.** At most two questions a round, each about one open field of one claim, or a request to confirm it, ranked by the share of the forecast window (for a fault in the past, of the history) at stake times the doubt. The person answers in words. The assistant passes the answer on through an answer tool whose reply has parts: yes, no, or partly, with the person's own version. An answer is matched to its question by the question's id alone, and counts as two texts.
6. **The forecast change.** A settled event changes the 100 paths: a stop sets them to zero over its ticks, a multiple scales them, a level moves their centre and keeps their spread. A settled fault in the history is bridged and the forecaster runs again on the cleaned history. A change is applied whole, to every path. The record's own doubt about a claim (a support of two against six, a word like "may") does not widen the forecast.

In the primary world on the locked tasks the assistant's notes cost $0.0034 a task on the cheap model, and the stand-in's answers $0.0023. In real use the first is the person's own assistant and the second is the person.

One development task (row 49 of the development set, task 110), traced by `python -m public.pwd4.walk 49`. Thirty texts reach the assistant. It files 14 notes. The record keeps 8 and sets 6 aside for their time. Four texts agree that an overpass is closed from 16:00 to 22:00 on the forecast day. One note reads `start_words: "16:00 – 22:00"`, `length_words: "six-hour operational window"`, `text_date_words: "DATE: 2024-01-15"`, and code places the six hourly readings from those words. With no question asked the record applies a stop, and scaled CRPS falls from 0.387 to 0.074. The record then asks: "Texts say … (traffic) drops to zero from 2024-01-15 16:00 until 22:00. Is that right? If not, what does happen then?" The person answers that traffic fell to one-tenth of its baseline. The assistant files `reply: partly`, `what: lower`, `size_words: "one-tenth of its standard baseline"`. Code reads 0.1, the record corrects the event, and the score is 0.033, the supplied reader's own. The sentence that answer rests on is in a report with no date, which speaks of the closure's readings in the past tense ("Sensor readings for the specific duration confirm that vehicle density dropped to exactly one-tenth …"). None of this person's five documents has a full date in a header (two give a day and a month with no year), so the strict stream keeps them all. The example shows the path from a text to a forecast change. It also shows the stand-in answering from what reads as hindsight.

## Second tests

A fix counted as an improvement of the loop only if it also helped somewhere other than the benchmark, or was a correctness fix with tests. `python -m public.pwd4.second replay` rewrites every file below except the time set, which its own tests check, and the last row, which `python -m public.pwd4.replies` rewrites. None of these tests has a held-out part: each was developed on in full.

| Test | What it asks | Result |
|---|---|---|
| [Time set](../public/pwd4/timeset.json), 2,359 cases | Does code read stated times and sizes and place them on a clock? Answers come from public calendars and from sentences of unlocked tasks | Every case passes. The generator was written alongside the reader, so this shows the reader does what was specified, not that the specification covers what people write. [The draft below](#the-draft-for-the-80-tasks-with-no-public-outcome) shows it does not, and [the tests of open faults](../tests/test_pwd4_known_faults.py) list more forms it misses |
| [Company chat](../public/pwd4/results/company-plain-cheap-r7.json), 981 turns over 17 seeds | Does the tool catch the 153 real reports, and leave 34 false claims and 794 other turns? | All three fields right on 90 of 153 reports in round 3, **118 in round 4**. Round 7 puts 13 more to the person, all 13 with the right question. Of the false claims, 24 drew a note and none became a forecast change. That says little: each turn is scored in a record of its own, where one note cannot become a change, and every false claim in this chat lacks an end. Where a report names no shop, the test's own truth picks the series it is filed under. The rule for lasting times was written on this chat, twenty minutes after its first run. 58 of 408 trap turns drew a note. When a report is repeated in the chat, each turn is a text: of 53 true events, 30 were carried by two or more turns, all 30 on one person's word, and the record applied 18 of them |
| [Answers set](../public/pwd4/results/answers-answer-plain-cheap.json), 228 cases | A claim is on record and the person answers in words. What does the record hold afterwards? | With the final rules: right in **227 of 228** with the answer tool and 180 with the note tool. With round 5's rules: 216 and 193. 226 with the other model family, 228 with the strong model. Half of the cases (114) check all four fields of the change that should stand. The other half pass when something does not happen: nothing applied, no stop applied, or the claim not removed. An answer about another stretch counts as right when the claim is left alone; the stretch the person names is not used. One of the twelve forms of answer and the tool's sentence about it were written together. The locked set then showed an answer this set does not hold: a No that only sharpens a size the record already had |
| [Retail stockouts](../public/pwd4/results/stockout.json), 500 product-stores | Does leaving stated past stockouts out of the forecaster's history help the days in stock? | With ten or more stockout days in 90: error on in-stock days **−2.0% [−4.0, −0.2]** with the rule as built. The rule tests each stated day against the readings and applies 668 of 2,539. Leaving out every stated day does better: −5.3% [−9.3, −1.3]. On all days, stockout days included, the rule's scaled CRPS is 1.0% worse [−0.4, +2.4]. With one stockout day: −0.0% [−1.2, +1.3] |
| [Retail ties](../public/pwd4/results/ties.json), 250 pairs | One note names the day of a past stockout and another names three or five days that contain it. Do the readings pick the day? | The true day stands in 85 to 100 of 250 pairs, the wrong one in at most 1, and neither in 149 to 165. When both notes are wrong, one still stands in 15 to 18. A true note with no rival stands in 109 of 250 |
| [One unconfirmed claim](../public/pwd4/results/ahead.json), 300 pairs | What is half-belief in a single text worth, by how often such texts are right? | Against ignoring the claim: +2.3% error when a quarter are right, −3.2% at half, −9.1% at three quarters. Not the default: the record cannot know which case it is in |
| [The weight of a denial](../public/pwd4/results/replies.json), 300 pairs | When should a bare "no" remove a claim two texts agree on? | Obeying the no wins unless the person errs more than about one time in six and the texts are right nine times in ten. Round 8's rule was dropped on this |

The retail rows use one forecast week (seven days from 25 June 2024) of FreshRetailNet, and their claims are constructed by code from real stockout records. An [earlier study here](public-data.md) gave the forecaster stockout information in another way and found its effect changing sign across five weeks, and negative in this one. The two results are not reconciled. The last two rows score against recorded sales, so a whole-day stockout counts as a day of zero demand, which it is not. The company's chat is synthetic. GIFT-Eval-CTX was planned as a second place and was not used: its release has no text to file notes from.

## The draft for the 80 tasks with no public outcome

Dr-CiK's 80 human-written tasks have no public outcome, so nothing can be scored here. The frozen loop was run on them once: the 18 texts a search of the pooled corpus returns for each task (the texts PWD3's draft read), the plain assistant, no questions, since there is nobody to ask. The [counts](../public/pwd4/results/final/draft.json) are public and the forecasts are a local file that **was not sent to anyone**.

| | PWD3 | PWD4 |
|---|---:|---:|
| Tasks whose forecast changed | 0 | **2** |
| Texts read | 728 | 728 |
| Stopped at the time step | 525 of 533 reader attempts | 64 of 374 notes |
| Kept on record | 2 changes | 114 notes, in 22 events |

The two columns count different things, attempts by PWD3's reader and notes by the assistant, so only the first row compares. The time step is no longer the wall: every clock in the set was taken (13 minutes to a year), and 310 of 374 notes pass it. Of the [64 that do not](../public/pwd4/results/final/draft-times.json), 47 give their time in words the reader does not take: a month named alone, a list of months, a quarter by its short name, a season, "the second and third weeks of April". The reader was built against the development tasks, which tick every second to every day. Slow series are written about differently, and none of the 39 tasks that tick weekly or slower changed. This was found on data the reader was not developed on, and was left unfixed in the frozen code.

Two of 80 is the larger point. Of the 22 events, 12 wait for a person: a field is missing, or one text stands alone. With a search that brings other subjects' texts (159 of 374 notes, 42.5%), a rule that one text is not enough, and nobody to ask, the record settles almost nothing. That is the design doing what it was built to do, and it is also the limit of the design where there is nobody to ask.

## PWD4. What is still weak

1. **With no question, a gain on held-back tasks is not shown.** 41.6% [−52, 84] in the primary world, and 13 of 28 changed tasks got worse. Two tasks of one template carry 33 of the points, and on the other 64 tasks, against the stack's gain on those tasks, the figure is 12.4%.
2. **The check set overlaps with earlier studies.** Its tasks share templates and subjects with the development tasks. Earlier reports give the answers of two of them. Texts of locked tasks reached the development runs of the pooled world. The order of lock, freeze and scoring rests on local history.
3. **The person is an oracle.** A strong model reads the documents the benchmark labels as true, most of them undated, some written after the fact. No real person was asked, and no control separates what the record's question adds from what the oracle knows. What a wrong answer costs is not known: at least 76 points on the development tasks with a confused stand-in, about nothing net on the locked ones.
4. **Seven kinds of fault are open**, each pinned by tests: no place for a gradual change, a field borrowed from a text that made no such claim, a count between kinds, an answer that is neither yes nor no, the mend of a long stretch, one text for a past fault, and "back to normal" read as an event. Six were seen during development and judged fixed or rare.
5. **Rules written on tasks fit those tasks.** Seven rounds of rules measured 3 to 38 points each on the tasks they were written on and between −1 and +4 on the locked ones. The same must be assumed of the second tests, none of which has a held-out part.
6. **The vote fits this benchmark.** True texts outnumber each kind of look-alike by construction. Nothing here tests text in which the wrong claim is the common one, or in which one voice is repeated: the record counts texts, not sources.
7. **Support is counted loosely.** A text that states another kind, or names only the day, adds to the support of a claim it does not make. Ends that tie are settled to the earlier one and the other is not asked about. A claim that lost a count can come back as a tie with a third. A rise or fall said to have begun before the forecast is applied whatever the latest readings show; only a stop is tested against them. An answer that corrects the hours removes the claim. [Synthetic tests](../tests/test_pwd4_known_faults.py) reproduce these faults. None was seen on a task.
8. **The answer channel depends on the assistant and is open.** Another model family loses 38.5% of the gain after asking. The loop controls only the tool's wording, and two revisions of that wording did not prevent this. An answer is matched to its question by an id that is on the card every assistant reads, and the record does not ask who sent it.
9. **Nothing the assistant writes can be checked.** The loop holds notes and not texts. One in ten start phrases in an audit was not in the text word for word. The kind, the status and what a size measures are the assistant's judgement. The check that a note is about this series compares the start of words the assistant wrote: a name with one more letter passes, and the same name written with a space for a hyphen fails.
10. **A forecast change is applied as certain.** A stop puts every path at zero, on a support of two as on a support of six. Scaled CRPS punishes a confident miss in full, and the two largest locked losses are such misses.
11. **Model replies were drawn once.** The intervals cover the draw of tasks. The same request was answered twice in different words during the locked run, and one phrase in one answer moved 7 points.
12. **Times on slow series, and other forms.** A month named alone, a list of months, a short quarter name and a season are not read. Clocks that stamp a week by its last day are not handled. Nor are "24:00", a month in lower case, a size written as a range, or a zone after a clock time.
13. **The check set is small.** 66 tasks in 28 blocks. Every interval is wide, and leaving out one block moves the no-question figure between 20% and 58%. The 80 human tasks cannot be scored at all.
14. **The benchmark's texts state their facts.** 84 of 85 reference changes are fully written out in them. Real documents and real chat will say less, and the company chat, the one test with conversation in it, is synthetic.
15. **Nothing builds up over time.** Every task is one-off. The "stream" is a pile with some texts removed: the record's open needs never steer what the assistant sends next.
16. **Size is never estimated.** A direction with no stated size does nothing until a person supplies one. A screen in round 3 found estimates harmful on this data, and that screen was on development tasks.
17. **Left in the frozen code.** The note tool asks for three fields that no code reads (a topic, a size as a number, a confidence); a [third version of the tool](../loop/form.py) drops them and was not adopted, because its gain did not repeat on a second model family. Three switches of the record were never varied. A variant that is better on both sets (two texts before past readings are called faulty) is not the default. A note with no status counts as stating that the thing happened.

## How to check PWD4, and what the evidence cannot show

Everything runs offline from recorded model replies. `python -m public.pwd4.second replay` rewrites 31 result files and none changes, and `python -m public.pwd4.final run` followed by `score` rewrites the locked table from the recordings. A rerun's 2,420 arrays of paths can be compared with [published digests](../public/pwd4/results/final/arrays.json). A [fresh clone](../public/pwd4/README.md) was taken through every command twice after the scoring. The first pass found four faults in the instructions, which were fixed. The second ran from the first command to the last and changed no tracked file. The commands and file locations are in the [PWD4 note](../public/pwd4/README.md).

* **Frozen behaviour.** [Tests](../tests/test_pwd4_known_faults.py) preserve the observed faults alongside the [corrections and additional checks](../public/pwd4/results/final/review.md).
* **Scope of the checks.** The additional diagnostics describe the scored tasks. Their selection depended on the observed results.
* **No evaluation data on the forecast side.** The loop's modules import nothing that reads targets, labels or roles, and the stand-ins get only their role's inputs ([tests](../tests/test_form.py)). A [guard](../public/pwd4/io.py) refuses evaluation files and evaluator modules in a forecasting process ([tests](../tests/test_loop_hardening.py)). It is a tripwire against a mistake and not a sandbox.
* **The lock is a convention with tripwires.** The door that hands out locked tasks opens only for the final scorer, every module that opens tasks is checked for a filter, and no development output names a locked task ([tests](../tests/test_pwd4_lock.py)). Those tests are searches of source text. Anyone could load the tasks another way; the list of locked tasks is public; and the text corpus was not locked, as said above.
* **The freeze covers 27 files.** A change to any of them after the freeze stops every locked step ([test](../tests/test_pwd4_final.py)), and none changed. The files the scores also depend on and the freeze does not watch (the scorer, the data loader, PWD3's modules, the model client) did not change either: `git diff 521ec9e4 HEAD` is empty for them. The scoring command refuses to write a table whose arms or samples differ, until an amendment is entered; it compares nothing else, and it would not notice a changed scorer. Digests of those files are in the [review counts](../public/pwd4/results/final/review.json), so a later change to one shows in the replay.
* **One fault in the recording harness.** The locked run recorded five lanes at once. Two lanes put the same question to the stand-in, the model answered the same request twice in different words, and the later write replaced the earlier. The offline rerun caught it before any score was read: the eager-assistant arm (`strict-r7-eager`) could not be replayed for one task, and that arm was recorded again alone. Because the first rerun had by then overwritten the recorded run's arrays, we cannot show that the other arms' offline paths equal those of the recorded run. The published numbers are those of the offline rerun, which gives the same 2,420 arrays every time. 51 of the primary arm's 72 answers were also asked for by an arm with another assistant, so the arms share answers and are not separate draws of them.
* **One word removed.** A scan before the commit found a word this repository excludes in a free-text field of two recorded replies, echoed from a made-up place name in a benchmark text. The loop does not read that field and both replies hold no note. The word was replaced, every arm was rerun offline, and the locked table is byte-identical.
* **Recordings.** The checksums show that the recorded replies are intact. The unsigned checksum file cannot verify that the provider returned those replies.
* **Replies that could not be read.** 12 of 31,038 recorded assistant replies and 1 of 1,046 recorded answers are not the JSON asked for. Each counts as an assistant that filed nothing.
* **Order of work.** The draft for the 80 tasks was built while the locked run was still recording and before any locked score existed, to find crashes on unseen clocks while blind to scores. No rule was changed because of it.
* **Cost.** $8.28 by the [receipts](../public/pwd4/results/costs.json) kept with every recorded reply, across all rounds: $0.42 for round 0, $0.44 and $0.78 for rounds 1 and 2, $1.71 for round 3, $0.21 for rounds 4 and 5, $1.11 for rounds 6 and 7, $0.48 for the last development arms, round 8 and the rehearsal, and $3.14 for the locked run and the draft ([by commit](../public/pwd4/results/costs-by-commit.json)). That is the cost of the replies that were kept. It leaves out calls that failed and were tried again, annotation costs and an estimated $0.40 at most for overwritten receipts. No separate total for those receipts is available. The retained receipts measure only the recorded requests.
* **The code.** The record is one class of about 1,400 lines. Under one ruff configuration 20 style findings remain in the PWD4 code and tests, 19 of them in frozen files. Several tests are searches of source text, and the replay tests skip in a checkout that has no build folder.
* **PWD2 and PWD3.** Their released files are unchanged and their replays still verify.

## Fixes after the check set

**PWD5 is a development study.** Known failures on the 66 spent tasks informed the synthetic requirements. No new PWD5 score was computed on them or used to select rules. The PWD4 headline above still describes the frozen system. The [new package](../loop/pwd5/) is a separate implementation that reuses the fine-clock reader and scale checks. The default record is much more willing to abstain.

**Two versions matter here.** The [experiment record](../public/pwd5/study.py) reproduces the measurements committed at `9f10f098`. The current [default record](../loop/pwd5/__init__.py) also addresses [additional cases](../tests/test_pwd5_closing.py) about numerical denials, retractions, changed topics, source repetition, signed histories, contrary readings, duration alternatives and unsupported ranges. Those changes have synthetic tests only. A changed question would need another answer. No new answers were collected or scored.

### What changed and where it fails

* **Filing.** The form offers a gradual change, a point, no effect and an unclassified lead. A cause alone can stay a lead. The reader normalizes compatible ranges to their midpoint and declines known ambiguous alternatives. It cannot verify a quotation against a text it never received. Named entities can still be confused with their geographic modifiers.
* **Agreement.** An ordinary action needs two sources reporting the same change. The comparison includes timing, effect, size, shape and normalized topic. The record uses source identities supplied by the host. Without them the current record counts origins linked by repeated normalized quotations once per version. The experiment used the first available origin or quote match and could miss a copy if the forwarding origin was already known. A reworded copy from another origin can escape. An undated fragment with a matching topic and kind can inform a question. It supplies no vote or missing value. Two overlapping actionable events block each other, even when compatible. A single unconfirmed report with a different start but the same effect and size can instead be ignored despite a different topic.
* **Asking.** The host authenticates the respondent separately from the question ID. A reply can confirm or narrow a complete claim. A contradiction can reopen it. Each person starts with two positive and one negative pseudocount. Independent feedback changes the weight. A complete firsthand account of a future event can act on its own above one half reliability. An unauthenticated note cannot. The experiment has no longitudinal feedback. The person's authority is assumed. The person can be reading the same source as the listener, and the reply loses that provenance.
* **Forecasting.** Historical edits require corroboration, whole readings and a check against the history. Gaps are filled so as to preserve a detected cycle. An unsupported long repair is withheld on a variable history. A linear ramp acts at each covered interval's midpoint. A point acts on one tick, even if an interval was filed as an instant. This can misstate a monthly total. For ordinary support of *s* sources the affected fraction of paths is *s/(s+1)*. A single firsthand account uses the person's weight, and a corroborating answer contributes that weight to the numerator in place of one whole vote. A stable draw applies an event across time. These are heuristics, sensitive to ensemble size. No calibration or guarantee that mending reduces future loss is implied.
* **Remembering.** A previously unsuccessful explanation is withheld for the same gap, scope, window, cause and normalized context. Different events may proceed. This depends on explicit prior feedback, and reordered words are a limited proxy for similar context. [Synthetic tests](../tests/test_pwd5_audit.py) exercise the rule. One-off tasks cannot test learning over time.

All 16 original [wanted behaviors](../tests/test_pwd5_pins.py) pass. The [historical reproduction tests](../tests/test_pwd4_known_faults.py) still pin the frozen behavior. Tests now supply independent source identities and use the authenticated reply channel where the scenario calls for them. Other faults included a denial that confirmed a stop, a decimal ramp that went to zero and a short fault that erased a whole reading. Additional [record](../tests/test_pwd5_audit.py), [amount](../tests/test_pwd5_amounts.py) and [time](../tests/test_pwd5_calendar_extra.py) tests cover those and related cases. The controls remain incomplete for unrestricted English, unknown sources, unreliable respondents and overlapping changes.

### What the time tests measure

[88 cases with answers](../tests/pwd5_calendar.json) were written independently, before the reader was seen. Exact agreement rose from **39/88 (44.3%) to 88/88**. Of 65 resolvable cases the earlier reader got 22 right. Of 23 cases requiring abstention it got 17 right. The cases cover single and multiple months, quarters, seasons, fiscal and week-ending periods, ordinal weeks, ambiguous dates, next quarter, summer and expressions relative to Ramadan. The rule needs explicit conventions such as hemisphere, fiscal naming and a local holiday date. A bare “after Ramadan” supplies no end. Weekly end stamps require an explicit setting. Recognized zone suffixes trigger abstention. These cases were used to implement the rules, so success measures conformance.

On the **80 unscored human tasks**, 728 texts yielded 374 frozen filings. The new record set aside 182 for subject, 93 as undated leads and 84 for unresolved or out-of-window time. Of the 15 remaining events, 10 lacked fields and 5 lacked support. **Zero forecasts changed.** PWD4 changed two and counted 64 time rejections under a different intake policy. The calendar tests do not establish better coverage here. The rebuilt draft was validated locally and never sent.

### Outside work that informed the rules

[Tool descriptions and examples](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools) informed explicit scope and examples of nearby causes. Schema validation alone cannot check a claim. [FEVER](https://aclanthology.org/N18-1074/) separates retrieval from assessing evidence. Here the second pass can retain an unresolved claim for a question. It has no corpus to search again. [Dong, Berti-Equille and Srivastava](https://www.lunadong.com/publication/dependence_vldb.pdf) motivate discounting copied evidence. We lack enough recurring observations to infer a network of copying. [SUTime](https://nlp.stanford.edu/software/sutime.html) distinguishes recognition from normalization against an anchor. We carried that distinction into the existing calendar code without adding a separate Java runtime or assuming one regional calendar.

### Listening and asking on development tasks

The [protocol](../public/pwd5/protocol.md) specified comparisons and predictions before collection. **This comparison used a privileged respondent with labelled supporting documents.** On 133 previously used Dr-CiK development tasks, listening plus the loop's question recovered 5.8% of the reference gain. A general question with no listening recovered 14.1%. The paired difference of −8.3 points has a descriptive 95% history-block interval of −25.8 to +13.6. We had predicted a positive difference of 5 to 20 points.

| Person's papers | Development tasks | General alone | Same general reply plus listening | Loop's question plus listening |
|---|---:|---:|---:|---:|
| Full strict set | 133 | 14.1% | 3.0% | 5.8% |
| Full strict set on dated subset | 74 | 5.3% | 0.2% | 4.2% |
| Latest dated day on same subset | 74 | 0.0% | 0.0% | 0.0% |

The full desk held the relevant papers left by PWD4's date filter, including undated texts. The 133 tasks span 57 history blocks. The 74 with a relevant header date in the history span 46 blocks. The last such day supplied 132 texts across the 74 tasks, exactly one for 43 of them. One slice happened to be the full set. The slice changes both amount and content. Day-only headers can straddle issue time, and the finite filter cannot exclude all hindsight. The loop used a specific question on 115 of 133 tasks and 71 of the 74. Otherwise it reused the general reply. Both methods used the same stand-in, relay instructions and policy for a direct future account.

Adding listening to the identical general answer cost 11.1 points [−24.2, +1.3]. Switching to the targeted policy with that record added 2.8 [−13.4, +21.9]. This changes the question and whether the relay can confirm an existing claim. Leaving out one block moves the general-plus-listening share anywhere from −3.4% to +6.3%. The general arm improved 16 tasks and hurt six. The loop improved five and hurt none. Listening alone changed **0/133** despite 2,266 filings on 4,428 texts. The record found 116 incomplete, 112 conflicting and 52 unconfirmed events, plus two explicit no-change events. With just the dated slice, no arm acted. The forecast thus depends heavily on what the person knows and what the record accepts. These results cannot attribute PWD4's gain solely to the person's knowledge. Its rule, relay and question budget differed. Its published development figures were 80.4% without asking and 103.8% after asking. This control and the human draft reuse the legacy parser, which can accept a missing status as a fact. The new form was exercised in the card study.

### Cards and the second pass on development tasks

The [rotation](../public/pwd5/prepare.py) took four different history blocks in each of five folds. Typical drivers came from the other folds' filings. The enriched card added the three largest lag-one surprises and an example decision inferred from the series. The diagnostic card gave only the supplied reader's operation kind and shape, or absence, to the filer. This is a privileged clue, not a deployable arm or a theoretical ceiling. Each of 664 text arrivals had three draws per card for each of two styles of one assistant. The common tool requested broad recall. The decision to file flipped across draws for 289 of 1,328 text and style combinations on the original card.

| Card | Document recall | Document precision | Note precision by source | PWD4 record, share of gain | PWD5 review, share of gain |
|---|---:|---:|---:|---:|---:|
| PWD4 | 89.4% | 35.2% | 30.8% | 101.8% | 0.0% |
| Enriched | 88.4% | 35.1% | 30.3% | 87.4% | 0.0% |
| Diagnostic | 88.3% | 34.8% | 30.8% | 103.5% | 0.0% |

The [filing study](../public/pwd5/results/summary.json) measures whether a document is labelled relevant, not the truth of a claim in it. The original card found 1,159 of 1,296 relevant document opportunities in six repeats. Of 3,297 filing opportunities with a parsed note, 1,159 were relevant. Its terse and eager recall rates were 92.0% and 86.9%. Across cards, 260 replies could not be parsed and counted as no filing. Every parsed note had a route and reason. Of 14,555 notes, **zero were kept**, 1,464 were marked for questions and 13,091 set aside. No questions were asked here. Kept-note precision is undefined. Subject mismatches or omissions (4,995), undated leads (4,430) and unresolved or out-of-window times (3,208) dominate.

The stricter review lost **101.8 points** on the original card and 87.4 on the enriched card. This compares two whole records on the same incoming notes, including differences in vocabulary, corroboration and forecast rules. The diagnostic clue gained **0 points** with the new review and **1.7** with PWD4's record. Both fall below the five-point stop rule. We stopped work on these cards. Total abstention makes the new review uninformative about better wording. On the older record the diagnostic difference spans −27.4 to +301.9 points. The 20 tasks have a small summed reference gain of 0.471. Of 10,000 paired block resamples, 38 had a nonpositive denominator and were omitted. Ratios above 100% are possible. They do not establish superiority.

### Two smaller development checks

* **Sparse truth.** The test keeps all distractors and only the first one or two relevant texts in arrival order, where available. PWD4's frozen record with a two-text threshold recovered 2.7% and 20.2%, against −25.9% and −11.7% for one. With all texts the corresponding figures were 80.4% and 62.4%. Requiring two helped by more points after thinning, contrary to prediction, but recovered little with one true text. Only the old confirm threshold changes. That record still lets some historical faults act on one report and joins fields across texts. The two-minus-one differences were +28.6 [2.0, 81.3] and +31.9 [4.6, 88.2] points with one and two relevant texts kept, and +18.0 [−6.1, 57.9] with all texts. These are exploratory text-count contrasts, with no evidence of source independence.
* **Native tool compatibility.** GPT-5.4 returned 31 parsed calls from 27 of 60 texts, covering 12 of 24 relevant texts. Document precision was 44.4% and note precision by source 38.7%. The first three arrivals per sampled history are a convenience sample. Calls were parsed without execution. This supports compatibility only.

The [descriptive audit](../public/pwd5/results/audit.json) contains the routing, draft, slice, channel and threshold counts. The [offline replay](../public/pwd5/README.md) checks [recordings](../public/recordings/pwd5/SHA256SUMS), [task losses](../public/pwd5/results/tasks.json), [draws](../public/pwd5/results/draws.json) and [path and trace digests](../public/pwd5/results/digests.json). Shares divide the total reduction in scaled CRPS against TimesFM by the supplied stack's total reduction on the same rows. For cards, average losses within a task first. The intervals condition on the recorded replies, with no adjustment for multiple comparisons, prompt choice or previous development work. Paid requests cost $3.22653 in total. No forecasts were submitted.

## One question per task (PWD6)

**What did targeting add with the same documents?** Each asking policy had to spend one question per task. The simulated colleague had only the listener's documents. On 133 Dr-CiK development tasks the ordinary question alone left the forecast unchanged with `StudyRecord`. Listening plus the targeted policy lost twice and tied 131 times against that baseline. Holding the filings fixed left one loss and 132 ties. Asking an incident owner for an explanation only they know remains [untested](limitations.md#asking-the-owner-of-a-gap).

The same filings and exchanges went to two readers. “Both” adds listening to the **identical ordinary reply**. “Target” adds listening and allows one tailored question, falling back to that same ordinary exchange. Loss is mean scaled CRPS, lower is better. A positive difference favours the right arm. Intervals resample 57 history blocks together 10,000 times. All results are development estimates. The same tasks informed the targeted policy. Two active blocks give little information about effect size elsewhere.

| Respondent and reader | Ordinary − target [95%] | Wins/losses/ties | Ordinary − both [95%] | Both − target [95%] | Wins/losses/ties for target vs both |
|---|---:|---:|---:|---:|---:|
| colleague, new | −0.0005737 [−0.0018507, 0] | 0/2/131 | −0.0000032 [−0.0000102, 0] | −0.0005705 [−0.0018507, 0] | 0/1/132 |
| oracle, new | −0.0004065 [−0.0018504, +0.0005903] | 1/2/130 | −0.0000032 [−0.0000102, 0] | −0.0004033 [−0.0018472, +0.0005932] | 1/1/131 |
| colleague, PWD4 | +0.0508240 [+0.0145969, +0.0895399] | 35/18/80 | +0.0573664 [+0.0254202, +0.0927463] | −0.0065424 [−0.0212228, 0] | 0/1/132 |
| oracle, PWD4 | +0.0569602 [+0.0232236, +0.0947886] | 32/15/86 | +0.0517449 [+0.0201432, +0.0877558] | +0.0052153 [−0.0000309, +0.0114440] | 4/1/128 |

With PWD4, the combined policy beat ordinary alone for both people. The notes account for more than the entire gain with the colleague. Switching the question with notes fixed helped only with the oracle on average, in four tasks against one loss. That interval includes zero. A reply-routing sensitivity changes that interval and the winning tasks. These are exploratory comparisons. Neither the old 87.1% nor the PWD6 combined gain isolates better questions.

The dated colleague held up to five documents sampled from the listener's own arrivals. Only 39 files contained potential support beyond timing by the independent label rule. Only seven of those tasks received a specific question. Across all tasks, 37 requests asked for a fresh account around a named time, one asked for a size and 95 repeated the ordinary exchange. No new question asked anyone to settle a named conflict. The oracle held the benchmark-selected supporting file, much of it undated. Equal question counts leave unequal reading and compute costs. These simulated contacts cannot establish what people know firsthand.

**Listening still fails the usefulness test.** Corroboration alone produced zero changes. Treating a dated sender or department header and matching words as a simulated issuer moved one forecast and harmed it. The document described a typical dip. A separate harm came from interpreting paused data logging as an empty road. The post-study reader treats those patterns as leads. Its new safeguards have synthetic tests and no measured effect estimate. PWD4 listening moved 52 forecasts, helping 35 and harming 17. The smaller harm count here reflects much lower coverage.

The new record keeps attributable leads, checks quoted spans and looks for field-specific evidence before acting. A reply of “noon” can supply just an end. The person must name a version to settle a split. Simulating the answer before asking and clipping its value to the forecast window fix the year-long priority example. Replaying the previous 63 conflict exchanges produced zero applied events before and after. The old questions supplied no version IDs. The new mechanism remains unproven on actual traffic.

[Development table, assumptions and offline reproduction](../public/pwd6/README.md) · [Paired losses and trace hashes](../public/pwd6/results/tasks.json) · [Archived corrections](../public/pwd6/errata.md). PWD4 and PWD5 releases remain unchanged. The next comparison needs independently separated incidents and sources.

### Which methods informed PWD6

The [active feature acquisition survey](https://ijcai.org/proceedings/2026/860) treats each observation as a choice with a cost. [Value of perfect information](https://inst.eecs.berkeley.edu/~cs188/textbook/vpis/vpi.html) compares optimal decisions before and after learning a fact. We set one interruption per arm and ranked plausible changes inside the remaining horizon. No calibrated probabilities of response or error, monetary utility or optimal price are available. No learned stopping policy is fitted.

[AdaCast](https://arxiv.org/abs/2612.01737) motivates checking for a gap before asking. We simulate a minimal answer on a disposable record. A failed check leads to a broader account or the ordinary fallback. This measures a policy under a fixed cap. It cannot establish when to stop paying for evidence. [Truth discovery](https://arxiv.org/abs/1505.02463) motivates preserving conflicting source claims and grouping copies. We require explicit authority to retire named rivals because common reporting errors undermine vote counts. We do not infer source reliability from agreement.

[RECAST](https://arxiv.org/abs/2612.09949) motivates a direct numerical reader. Our adaptation translates median edits into path shifts. [SwingState](https://arxiv.org/html/2612.17741v1) motivates changing acquisition with the reader fixed, then changing readers with the same exchanges. These are local adaptations. [CastWorld v3](https://arxiv.org/html/2611.15262v3) saves versions and tests freezing external access after the first version. Here we retain history, passive and post-answer forecasts. A fresh test of this design would still have only one revision. Testing the value of continued access needs a separate multi-round design. The evidence here cannot establish the value of adaptive stopping.

## PWD3. The listener before the write tool

**The frozen listener recovered 31.4% of the supplied stack’s gain without asking anyone.** Its first search did better than its final decision. Three reading rounds cut error against the previous cross-fitted listener, but the result still falls short of the earlier 50% goal. The clearest change was in what the reader could express. It retained 28 of 85 exact reference operations, up from eight. Adding every supporting document to the previous listener’s search did little.

**All 199 labelled Dr-CiK tasks had been scored before.** These are five-fold development estimates. The 80 human-written tasks have no available scores. On those tasks the new listener accepted **zero** changes. Its verified local draft reproduces the history-only forecasts exactly. Nothing was submitted.

[Full tables](../public/pwd3/results/tables.md) · [Task and round details](../public/pwd3/results/tasks.jsonl) · [Protocol](../public/pwd3/protocol.md) · [Offline replay](../public/pwd3/README.md) · [Earlier 99-task release](#pwd2-the-original-99-task-evaluation)

[Diagnosis](#where-the-old-listener-lost-the-gain) · [Reader and timing](#how-the-listener-decides) · [Ablations](#what-each-change-recovered) · [Open search](#open-search-and-stopping) · [Questions](#messages-and-questions-are-simulations) · [Failure checks](#failure-checks-and-the-human-draft)

## PWD3 in three settings

| Setting | Information available | Scaled CRPS ↓ | Stack gain recovered |
|---|---|---:|---:|
| History | TimesFM 2.5, 100 paths | 0.314673 | 0% |
| Supplied evidence | PWD2 forecast stack | 0.240252 | 100% |
| Supplied evidence | PWD2 loop reader | 0.232970 | 109.8% |
| Corpus with look-alikes | Previous pooled listener, refitted by fold | 0.307123 | 10.1% |
| Corpus with look-alikes | **PWD3 pooled listener, stopped** | **0.291312** | **31.4%** |
| Corpus with look-alikes | Open search, first round | 0.301026 | 18.3% |
| Corpus with look-alikes | Open search, stopped | 0.326472 | −15.9% |
| Controlled messages | Rewritten corpus, stopped | 0.329143 | −19.4% |
| Simulated people | One pooled read, two learned questions | 0.290078 | 33.0% |

![Gains over history in the supplied, pooled and simulated conditions](../public/pwd3/results/worlds.svg)

We divide each mean error reduction from history by the reduction from the supplied **stack**, keeping the earlier denominator. Against the supplied **reader** the new listener recovered 28.6%. Both supplied results use previously recorded reference methods with privileged, distilled evidence. A listener can sometimes beat either benchmark on an individual task. The earlier 15.8% used only the 99 cases in that release. The all-199 historical pooled result is 0.306735, or 10.7% recovered, and includes its training tasks.

The document listener beat history on 45 tasks, lost on 15 and tied on 139. Its mean gain was 0.023361 with a paired 95% block interval of [0.005489, 0.042049]. One task supplied 24.2% of the net reduction. Against refitted PWD2 the gain was **0.015811 [0.000446, 0.031865]**, with 42 wins, 20 losses and 137 ties. It was positive in every fold, ranging from 0.004011 to 0.037746. Giving every history block equal weight cuts that gain to **0.002800**. Omitting any one block gives 0.011553 to 0.019711 with the remaining tasks equally weighted.

## Where the old listener lost the gain

The [diagnostic runs](../public/pwd3/diagnose.py) used the same five partitions as the new reader. The initial timing intervention accidentally changed the corroboration check. The table shows the corrected version. These are privileged comparisons, never available to a working listener.

| Change to the previous reader | Final error | Share of its gap to the supplied reader closed |
|---|---:|---:|
| Original algorithm, detector and trust fitted on other folds | 0.307123 | 0% |
| Add all supporting documents across the three searches | 0.307606 | −0.65% |
| Keep only supporting texts from the original final pile | 0.310683 | −4.80% |
| Also supply matching times on that pile | 0.302996 | 5.57% |
| Add all supporting documents, then filter the resulting pile | 0.311575 | −6.00% |
| Add, filter and supply matching times | 0.304751 | 3.20% |
| Give the reader the distilled evidence | 0.232970 | 100% |

![The diagnosis compares each privileged intervention against refitted PWD2](../public/pwd3/results/diagnosis.svg)

The gap is 0.074152. On the original trajectory, filtering contributes −4.80 percentage points, matched times +10.37 and the remaining switch to supplied evidence +94.43. On the augmented trajectory the increments are −0.65, −5.35, +9.20 and +96.80. These decompositions depend on order. The residual contains missing proposals, unrecognized links, scope, numerical interpretation, evidence wording and downstream checks. No intervention isolates one true cause for that entire residual.

* **Exposure.** Search saw 998 of 2,327 task-specific supporting documents across 195 tasks. The final pile held 324 supporting texts among 658, across 143 tasks. Adding all 2,327 raised the number of retained supporting texts to 394 among 722. The extra texts can change later queries and compete for limited attention. This tests access under the existing reader.
* **Selection.** We froze each search trajectory, filtered the last pile including later drift witnesses, and re-read it with the original sampling, repair, vote, corroboration, history and shrinkage machinery. A filtered set of long documents can still omit the right claim. The supplied arm can contain a much cleaner synthesis.
* **Time.** We reused the filtered draws and repairs. A unique match on kind, unit, value, upper value, direction and shape permits copying a supplied window. The evaluator adds only explicit clock tokens, preserves the original pointer and magnitude quote, reruns the checks and falls back on a failed match. There were 117 successful bindings before voting on the original pile and 120 after augmentation, including repeats and superseded draws. Generic masks can match an unrelated event. Many operations have no match.
* **Timing correction.** The early diagnostic included event prose from the supplied quote. The corrected diagnostic omits it. The pre-build run still inserted an ongoing-event cue and changed the time source. It scored 0.295395 on the original pile, as recorded in the protocol, and 0.302689 on the augmented one. That could bypass corroboration. Preserving both checks weakened the result. This correction changed the diagnosis alone.

The supplied reader applied 85 operations across 78 tasks. An agreement requires the same operation, unit, value, upper value, direction, shape and exact affected indices. Source identity can differ. This is a proxy for finding a useful claim. The benchmark supplies document roles and lacks a complete list of correct operations. The other 121 tasks have no reference operation.

| Reader | Seen in at least one validated proposal | Missed execution that round at least once | Retained at any round | In the final decision |
|---|---:|---:|---:|---:|
| Historical PWD2 | 19 | 13 | 10 | 8 |
| Cross-fitted PWD2 | 19 | 12 | 10 | 8 |
| PWD3 | 40 | 13 | 28 | 28 |
| PWD3, fresh record each round | 40 | 13 | 30 | 29 |
| PWD3, single mixed read | 29 | 9 | 20 | 20 |
| PWD3, code scoring | 38 | 10 | 28 | 28 |
| PWD3, old time rules | 26 | 8 | 18 | 18 |
| PWD3, controlled messages | 19 | 9 | 11 | 11 |

The first three counts use full traces, including later rounds after a stop. The final count uses the selected round in PWD3 and the last round in PWD2. The fresh rebuild retained one more match at the end than the primary. A miss and later acceptance can both occur. In refitted PWD2, 19 matches reached a ballot and 16 survived voting at least once. Only two previously applied matches disappeared by the end. **Most reference effects never entered a valid draw.** This moved the priority from majority voting to producing and checking concrete proposals. The stage checks differ across readers. See [old draws by task](../public/pwd3/results/effects.csv), [per-reference flags by round](../public/pwd3/results/tasks.jsonl) and the [post-prediction comparison](../public/pwd3/results/coverage.json).

## How the listener decides

1. **Look for a missing fact.** Chronological backtests flag a past interval when loss is positive and the mean of the available detector votes exceeds 0.6. A separate forward need uses forecast dispersion, with a floor. A future shock cannot be discovered by backtesting its outcome. The highest-priority unfilled kind drives the next search. An unresolved confirmation, date or size can supply the next question. The rule tracks only two broad kinds, repair and change. One accepted event can make a second event harder to notice.
2. **Choose texts.** A lexical index ranks 10,340 distinct pooled texts (10,342 documents less two duplicates) using series terms, dates, aliases and cues. It includes other tasks and the unlabelled split. The document condition builds **one shortlist of up to 18**. The need changes which six to read next. Twenty tasks had fewer than 18 texts and seven had no new text in round three. Code can inspect shortlist wording before opening the texts to the language model. The first-pass cards depend only on series and source, so they can be cached. The grouped reader sees the record and need first. The reader borrows the supplied reader’s prompt, schema and numerical operators. It changes how hypotheses are generated and selected.
3. **Check the claims.** The cheap model (DeepSeek V4 Flash) proposes seven verbatim fields, a judgment and operations. We retain only exact substrings as field quotes. Of 3,487 cards, 1,046 came from supporting documents, 1,349 from local distractors and 1,092 from outside that task. We discarded **9,137 nonempty field strings** that failed the substring check. These include formatting and normalization differences. A missing field quote does not veto an operation. The validator uses the whole cited text, including a separate clock source where given. Entity tokens, variable aliases, overlapping dates, sign, units, observed history and repair feasibility are imperfect checks.
4. **Read candidates.** We try singleton operations and up to two further reads per round with DeepSeek V4 Pro. Shared event words or dates and compatible direction can link up to three reports. Among 1,119 further reads, 944 grouped multiple documents. No cross-document operation entered the primary record. Of 31 structurally valid linked proposals, 14 failed the fitted score, 11 repeated recorded facts, four hurt replay, one failed compatibility and one raised a dispute. A single mixed read did retain three links with supporting documents on both ends.
5. **Rank and decide.** A ridge logistic model predicts document support. Its inputs include checks, selected quote indicators, a MiniLM logit, a judgment from the card call, compatible texts and prefix replay. Each cited source must score at least 0.5. We fit on singleton candidates or a fallback row, weighting each text once per task. The all-data fit used 3,508 rows, 1,064 positive. Training sees agreement on the full shortlist. Execution sees the current subset and can reuse the same operation features on both endpoints. A score measures relevance under that proxy, with no calibration guarantee for a chain. A model can learn synthetic cues even without raw words or IDs. Neither the local relevance score nor the card judge verifies a numerical claim independently.
6. **Keep the record.** The log includes both source IDs, original witness texts, window, affected ticks, learned round, checks and replay counts. Each new text is compared with every previously recorded fact. There were 652 comparisons, 15 confirmations, 11 contradictions and 24 possible contradictions. Competing versions prompt a confirmation request. Replacing a repair requires a new witness and a better positive result on identical untreated history ticks. The record never evicts a forward claim on a later opinion. Overlap can conflate simultaneous events, and disjoint dates for the same event can escape conflict detection. Only the first outstanding request is pursued. A last-round dispute can remain open.

There were 3,436 attempted operations and 3,124 validation failures. The reader accepted 66 of the 312 structurally valid candidates. One replaced a prior effect. The stopped record held **65 effects on 60 tasks**. All cited texts were supporting for 47 of the 65. It included 39 repairs, 22 excursions (temporary level changes), two stops and two mean shifts. Sixteen repairs had no untreated validation ticks. Forward effects have no outcome test at decision time. A document’s role cannot establish the units or truth of a particular claim.

### Which times became usable?

The [resolver](../public/pwd3/clock.py) handles explicit document dates for relative references, month and quarter boundaries, ranges, durations, repeated intervals, weekdays and named hours. A second cited text can supply the clock. Ambiguous relative dates have no default issue-date anchor. Rejected proposals remain in the trace and unresolved ones request a date.

| Same original attempts | Unsupported before | Distinct source/window pairs | Clock now binds | All binding checks pass | Still unresolved |
|---|---:|---:|---:|---:|---:|
| PWD2 original 99 | 1,130 | 418 | 145 | 90 | 985 |
| PWD2 original 199 | 2,007 | 740 | 244 | 147 | 1,763 |
| PWD2 refit 199 | 2,027 | 736 | 259 | 170 | 1,768 |

The original 1,130 counted repeated failed draws. The 145 recoveries concern 38 distinct pairs. A successful bind still faces the policy checks. On PWD3’s different set of attempts, 2,572 failed a broader time test including malformed, out-of-range or incomplete windows. The 1,389 unsupported-token errors and 659 unconfirmed duration or repetition errors were the largest groups. Comparing 2,572 directly with 1,130 would confound proposal volume, sample, and definition.

[Reproducible counterexamples](../tests/test_pwd3_proof.py) show the remaining risks before scoring. An hours-only proposal for a dated event can spread one morning over seven mornings. A delivery duration can validate an unrelated sales effect. An intervening phrase in “will not in fact increase” defeats the negation screen. The minute part of “11:10 pm” can be read as a separate hour. The fitted score gives no assurance that these errors will be caught.

## What each change recovered

![Unrestricted and stopped curves by condition](../public/pwd3/results/curves.svg)

Only the mixed reader, old time rules and open batches with the new reader had strictly decreasing mean error at every step in both the raw and stopped curves. The primary stopped curve was **0.314673 → 0.289648 → 0.291625 → 0.291312**. The last decision beat round one on ten tasks, lost on three and tied on 186. Its mean was worse by 0.001663. Two losses began in round two. A third began in round three.

* On **case 227** (a benchmark task id) the source was relevant. A normalized traffic level of 1.0 became an absolute observation in a series in the thousands. Error went from 0.109100 to 0.865473.
* On **case 198** a distractor about maintenance added an untestable historical mask. The supporting document’s multiplier stayed in the record but now acted on the wrong base. Error went from 0.051266 to 0.349075.
* On **case 202** a distractor prompted a one-day repair in round three. Its positive replay on 34 historical ticks did not transfer. Error rose from 0.068349 to 0.077321.
* In the unrestricted trace on **case 203**, the only replacement won a paired comparison on 26 history ticks, from 0.001137 to 0.001420 gain. Its unrestricted future error rose from 0.0256 to 0.0282. The stop had already locked round one.

The old reader lost its correction on task 193. PWD3 never validated that correction, so persistence could not rescue it. In contrast, on task 189 a cited hourly drift of 0.0874 was retained over 156 history ticks. Its first forecast mean moved from 13.8953 to 0.6245. Scaled CRPS fell from 1.295563 to 0.170572 without any untreated replay ticks. The [walkthrough](../public/pwd3/walkthrough.py) shows the decisions, discarded fields and supporting quote.

| Switch from the stopped primary | Variant error | Gain from including the component | Paired 95% block interval |
|---|---:|---:|---:|
| Rebuild from cumulative texts each round | 0.290136 | −0.001176 | [−0.005712, 0.001829] |
| Replace the cascade with one mixed read | 0.290756 | −0.000555 | [−0.011365, 0.007751] |
| Replace fitted scores with code scores | 0.291276 | −0.000036 | [−0.004391, 0.004470] |
| Use legacy clock binding | 0.294102 | +0.002790 | [−0.008312, 0.012045] |

![Intervals for one-switch variants and incremental questions](../public/pwd3/results/ablations.svg)

All four intervals include zero. The timing advantage reverses under equal block weights. The code scoring variant still uses the card and group readers. The mixed reader still computes card features but suppresses singleton proposals. Resetting the record also changes subsequent needs and rereads. Each switch can change later inputs. The complete system also changed the search order, extraction, voting and forecast shrinkage relative to PWD2. These contrasts cannot distribute its gain among components.

### Open search and stopping

The candidates were chosen using full observed history, including ticks used in prefix replay. These backtests are decision heuristics. Both policies use the first nonzero replay signal on historical repairs, with tolerance 10⁻⁸. A win locks the current forecast and a loss restores the prior one. With no signal the policy continues. We generated full traces and applied the rule to each prefix. The primary also rejects adverse repair proposals before stopping. Open search can incur a rollback. Forward claims alone cannot trigger the stop.

| Policy | First | Second | Third |
|---|---:|---:|---:|
| PWD3 unrestricted | 0.289648 | 0.291638 | 0.291325 |
| PWD3 stopped | 0.289648 | 0.291625 | 0.291312 |
| Open unrestricted | 0.301026 | 0.330427 | 0.349264 |
| Open stopped | 0.300885 | 0.332379 | 0.326472 |
| Open batches with PWD3 reader, unrestricted | 0.309296 | 0.303822 | 0.299640 |
| Open batches with PWD3 reader, stopped | 0.309296 | 0.303925 | 0.299830 |

Against **open round one only**, the stopped primary gained 0.009715 [−0.011943, 0.030404]. Against stopped open it gained 0.035160 [−0.004104, 0.091729], and against stopped open batches with the new reader, 0.008518 [−0.002188, 0.022627]. There is no clear winner in these comparisons. Open makes fresh queries. The hybrid keeps its adaptive batches and runs the new reader on top, costing 7,828 logical requests versus 3,288 open and 4,805 pooled. It is a reading sensitivity with extra work. No cost saving is inferred from stopping.

## Messages and questions are simulations

**Controlled chat.** A fixed grammar renders each document as a short exchange and messages. The [faithfulness check](../public/acquisition/people.py) verifies the turn order, allowed edits, protected names, dates and numbers. We run a separate search and reader over the rewritten pool. The two conditions shared 3,456 of 3,487 task/text pairs. This combines changes in ranking and reading. This tests sensitivity to controlled wording changes. Natural conversation remains untested.

The stopped chat score of **0.329143** was worse than history. Only 11 reference effects survived. On task 43 a distractor’s four-knot level was applied to the forecast and raised the capped score from 0.582384 to 5. Removing that block reverses the sign of the comparison with history. The primary documents beat the chat variant by 0.037832 [0.002012, 0.095739].

**Simulated people.** We split each inferred job within a task by true support class on the evaluator side. This created 1,294 holders, 543 with supporting material. Each holder has only one class of document. Duplicate jobs reveal that both classes exist. The policy sees jobs and opaque IDs, breaks ties by ID, and has no feature distinguishing people with the same job. Reversing all binary tags preserves the directory. Changing one can change the roster. A wrong person has no supporting holding, so wrong-person counts and distractor replies are mechanically linked. This is a privileged construction on benchmark evidence.

The learned rule estimates whether a supporting holder has a cue for the missing field. It trains on job and topic features, using the initial topic in training even though questions evolve. The fixed rule uses expertise and field matches. The random rule hashes remaining IDs with the step and one fixed seed. Each starts with the identical first pooled read and replaces the next two searches with one question each, without early stopping. Each person is available once. A seeded draw gives 12% uncertainty and 8% mistakes. A mistake sends a different held document if possible. No reply invents a number. The same reader and checks process each returned text.

| Rule | Questions per task | Error | Stack gain recovered | Wrong person / questions | Gain per question |
|---|---:|---:|---:|---:|---:|
| Shared first search | 0 | 0.289648 | 33.6% | — | — |
| Learned | 1 | 0.289585 | 33.7% | 71 / 199 | +0.000063 |
| Learned | 2 | 0.290078 | 33.0% | 184 / 398 | −0.000215 |
| Fixed | 1 | 0.289550 | 33.8% | 114 / 199 | +0.000098 |
| Fixed | 2 | 0.289644 | 33.6% | 218 / 398 | +0.000002 |
| Seeded random | 1 | 0.287863 | 36.0% | 106 / 199 | +0.001785 |
| Seeded random | 2 | 0.287876 | 36.0% | 234 / 398 | +0.000886 |

![Score, wrong person count and gain per question for each policy and budget](../public/pwd3/results/asking.svg)

The learned rule asked for 265 dates, 97 sizes and 36 confirmations. It received 185 supporting texts, 155 distractors and 58 empty replies. Eleven replies repeated a seen text. The 329 new texts led to 277 failed proposals and 29 decisions, including only five acceptances. Those changed five forecasts, helping three. One was the harmful task 198 repair. The mean gain of two questions over none was −0.000430 [−0.004314, 0.002857]. The other two policies changed three and seven forecasts respectively. Learned final paths differed from fixed on four tasks and from random on six. The intervals for both comparisons include zero. Asking fewer wrong people did not translate into better forecasts. One seed does not measure variation across random runs. The 2,697 requests in unrestricted document logs are internal missing fields, with **zero** questions sent to people.

## Failure checks and the human draft

Two [exploratory checks](../public/pwd3/results/exploratory.json) followed inspection of the development results. They have no role in configuration selection.

* A scale and past-range veto on existing effects changed only document task 227, bringing the mean to 0.287511. It missed chat task 43 because four knots lay within an earlier corrupted range. It did not resolve which event or measurement the level described.
* A second selector used only the single best positive historical repair from singleton cards in search order. The three scores were 0.307585, 0.307303, 0.306664 for documents and 0.313656, 0.313268, 0.312961 for chat. Restriction to testable repairs reduced chat damage. It also discarded forward evidence and untestable drift corrections.

The [frozen all-block fit](../public/pwd3/final.json) ran in listen mode on all 80 unlabelled human tasks. It saw 728 task/text pairs and made 212 further reads. Of 533 attempted operations, 525 failed the broad clock check, six failed other structural checks and two reached a decision. A proposed 5.6 level scored 0.290 against the required 0.5. A proposed 2,800 level failed scope. The 307 unsupported-token errors and 74 invalid durations illustrate how poorly these checks covered the human material. Human frequencies include weekly, multi-month and annual spacing absent from the development set. The inherited adapter excludes the final observation when it coincides with the first forecast tick on 17 tasks. It preserves missing history values.

The [local draft digest and trace hashes](../public/pwd3/results/draft.json) match a fresh reconstruction. All 80 forecast arrays equal the history baseline at every round. The forecast file therefore has the same SHA-256 as PWD2’s draft. These tasks have **no public score**. No setting was changed to induce activity on them. A submission of these bytes could only measure the history forecast.

## How to interpret and reproduce the estimates

The [fold assignment](../public/pwd3/folds.json) and decision rule were committed before the diagnostic fits. The primary decision, coefficients and alternatives were fixed after diagnosis and before scoring new methods. Five folds contain 40, 40, 40, 40 and 39 tasks across 85 history blocks. The old detector and trust are refitted on four folds for the control. New fitted coefficients use those same training partitions, with the held fold excluded. The common detector in PWD3 has fixed, equal voting weights. Earlier reference methods and previously made engineering choices can reflect experience with both halves.

No development task shared an exact history or a local document with its training folds. However, **116** shared an entity, 47 a past clock and 36 a description. The shared corpus also meant that 1,031 of 3,487 shortlisted task/text pairs involved a text shortlisted during training. The pool includes human texts. Source overlap, synthetic patterns, hindsight in generated descriptions and unknown pretraining exposure all limit interpretation.

The [local metric](../public/metrics.py) averages empirical CRPS over forecast ticks, scales by the mean absolute target and caps each task at five. We give tasks equal weight. The 10,000 paired whole-block bootstrap draws hold predictions fixed. The intervals omit refitting, overlapping training sets, development selection and multiple-comparison adjustments. They describe this sample. The official scorer is private.

Separate programs handle [training](../public/pwd3/train.py), [forecasting](../public/pwd3/predict.py), [privileged diagnostics](../public/pwd3/selection.py) and [evaluation](../public/pwd3/evaluate.py). A worker receives detached series, hashed texts and numeric parameters. The primary replay runs separately from the directory. An asking worker can access detached holdings, and workers load multiple fitted models. The policy for a task receives its assigned coefficients. Audit hooks and tests guard against accidental reads. They do not isolate hostile code or enforce per-fold process boundaries.

**New recorded usage was $8.416717 for 18,726 responses** through OpenRouter. Flash handled cards and Pro handled grouped reading. The prior sampler retained Qwen for diversity. Earlier exact requests replayed free. The local numerical and relevance models required no hosted calls. Missing receipts from failed requests and unrelated account charges cannot be reconciled here. See [usage and attribution](../public/recordings/pwd3/README.md), the [per-stage ledger](../public/pwd3/results/costs.json), [complete contrasts](../public/pwd3/results/summary.json) and [replay instructions](../public/pwd3/README.md).

---

## PWD2. The original 99-task evaluation

On 99 held-out development tasks, **the pooled listener recovered 15.8% of the gain from being handed the evidence**, at zero questions. It improved on history alone on five tasks, hurt one and tied on 93. One task supplied 77% of the net gain. The strongest result was upstream of this search problem. Given the evidence, the new reader lowered mean scaled CRPS from 0.21394 to 0.20152.

| Frozen decision | Result | Verdict |
|---|---|---|
| 1 · Supplied evidence | The stack beat the strongest observed no-context control by 20.6% and cleared the practical tolerance against the strongest gold control. | Passes the local test |
| 2 · Recovery and search | 15.8% recovered against a 50% minimum. The point estimate favors the listener over open search, but the paired interval crosses zero. | Fails |
| 3 · More rounds and more training | Error rose at round two. Training on all design blocks increased final error by 0.00402 against the zero-block policy. | Fails |

The [protocol](../public/acquisition/protocol.md) specifies all three rounds and the tests. The 100 design and 99 held-out cases are parts of **previously used development data**. The first experiment saw all 199. The pooled corpus also includes text from other splits. Hindsight in synthetic descriptions can make supplied context unusually useful. The 80 human-authored tasks have no public outcomes. No submission was sent.

[Every held-out arm](../public/acquisition/release/heldout.md) · [Every design arm](../public/acquisition/release/design.md) · [All omission checks and diagnostic counts](../public/acquisition/release/heldout-analysis.json) · [Model receipts by stage](../public/acquisition/release/costs.json)

## Rounds

![Held-out forecast errors by round, with the two supplied-evidence references](../public/acquisition/release/heldout-rounds.svg)

| Arm | R0 | R1 | R2 | R3 | Stack gain recovered | Questions (taps)/task by R2 | By R3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| pool | 0.294895 | 0.283320 | 0.293297 | 0.282117 | 15.8% | 0.00 | 0.00 |
| open | 0.294895 | 0.275875 | 0.300482 | 0.330534 | -44.0% | 0.00 | 0.00 |
| local | 0.294895 | 0.287607 | 0.288482 | 0.290476 | 5.5% | 0.00 | 0.00 |
| chat | 0.294895 | 0.292503 | 0.290863 | 0.292369 | 3.1% | 0.00 | 0.00 |
| ask | 0.294895 | 0.287607 | 0.284674 | 0.284674 | 12.6% | 0.90 | 1.62 |
| fixed | 0.294895 | 0.287607 | 0.284674 | 0.284674 | 12.6% | 1.00 | 1.97 |
| prior | 0.294895 | 0.287607 | 0.284674 | 0.284674 | 12.6% | 1.00 | 1.99 |

Lower scaled CRPS is better. Every task has equal weight. Recovery divides the reduction from TimesFM by the reduction from TimesFM to the frozen stack. The reference gain is 0.08095. The listener also has profile fields for search. History alone and the supplied reader lack those fields. This is an end-to-end ratio. Using the new supplied-evidence reader instead gives **13.7%** recovery. Both references are empirical. The design half showed a smaller gap closed, **4.6%**, and a better first round than last round.

![Design forecast errors by round](../public/acquisition/release/design-rounds.svg)

The primary listener is the pooled arm at R3, fixed in advance. R0 uses history alone. A skipped round carries the previous forecast forward. Gains below are the reduction in mean error, with a paired 95% percentile interval from 10,000 draws of 42 whole blocks. Draws preserve task weights. The equal-block column instead weights each block equally. W/L/T counts wins, losses and ties for the candidate. These intervals have no multiplicity correction.

| Control | Candidate | Gain | 95% interval | Equal block gain | Relative | W/L/T |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| timesfm | loop/pool/r3 | +0.012778 | [+0.00056, +0.03416] | +0.006886 | 4.3% | 5/1/93 |
| timesfm | loop/pool/r1 | +0.011574 | [+0.00128, +0.02725] | +0.006190 | 3.9% | 8/1/90 |
| loop/pool/r1 | loop/pool/r2 | -0.009977 | [-0.02608, -0.00025] | -0.005583 | -3.5% | 2/6/91 |
| loop/pool/r2 | loop/pool/r3 | +0.011181 | [-0.00005, +0.03285] | +0.006279 | 3.8% | 4/3/92 |
| loop/open/r3 | loop/pool/r3 | +0.048417 | [-0.00913, +0.15090] | +0.055533 | 14.6% | 14/10/75 |
| timesfm | loop/ask/r3 | +0.010220 | [+0.00027, +0.02236] | +0.005112 | 3.5% | 11/3/85 |
| loop/ask/r1 | loop/ask/r3 | +0.002933 | [+0.00000, +0.00937] | +0.001383 | 1.0% | 1/0/98 |

The open agent started better at R1, then deteriorated. At R3 the estimated gain over it was 0.04842. Omitting the block containing tasks 50 and 71 leaves only 0.00707 [−0.01372, +0.03298]. Omitting the block containing task 189 leaves 0.00304 over TimesFM with a lower endpoint just below zero. The apparent recovery depends heavily on a few histories.

## What was retrieved and what moved forecasts

Of 1,153 local supporting task–document pairs, pooled search exposed 509 to the reader. It retained 160, reaching at least one supporting source on 69 tasks. Just **five supporting documents and one distractor** supplied the six final effects, five history corrections and one stop. Neither an exposed source nor a retained source guarantees a useful numerical adjustment. The pooled arm logged 1,130 unsupported clock tokens in 2,013 parsing errors across repeated draws, repairs and rounds. These are attempts and can count the same underlying problem many times.

| Arm | Support seen | Kept S | Kept D | Kept O | Used S | Used D | Used O | Effects | Resolved | Tasks with effects |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| pool | 509 | 160 | 109 | 65 | 5 | 1 | 0 | 6 | 0 | 6 |
| open | 384 | 254 | 256 | 156 | 12 | 7 | 4 | 26 | 2 | 19 |
| local | 639 | 195 | 148 | 0 | 8 | 5 | 0 | 11 | 2 | 10 |
| chat | 637 | 195 | 135 | 0 | 4 | 1 | 0 | 5 | 0 | 5 |
| ask | 266 | 71 | 71 | 0 | 11 | 7 | 0 | 17 | 2 | 14 |
| fixed | 260 | 72 | 75 | 0 | 11 | 7 | 0 | 17 | 2 | 14 |
| prior | 272 | 74 | 76 | 0 | 11 | 7 | 0 | 17 | 2 | 14 |

S counts local supporting documents, D local distractors and O documents from other tasks. Each task–document pair counts once per column. Used documents supply a timing or effect field in a final applied operation. One operation can use two documents. A resolved link requires distinct locally supporting timing and magnitude sources. This is a conservative proxy for joining facts. No pooled operation passed that two-source test. The paper's semantic evidence matching answers a different question.

### Why the curve bends

* **Task 189 supplied most of the final pooled gain.** A rolling miss raised a question about Vector-Mesh V5 occupancy on 16 January 2024. The first two searches retained an out-of-task document and a local distractor. Neither changed the paths. The third found a supporting engineering report with an additive drift of 0.0874 per hour. The correction covered 156 historical ticks and had trust 0.8. The 18 January 03:00 mean moved from 19.971 to 8.468 and sCRPS fell from 1.29556 to 0.31707. No untreated replay ticks survived. The change passed the evidence and history checks without an observed replay benefit.
* **Task 193 accounts for most of the second-round loss.** The initial reader applied a supported correction and reduced error from 0.96394 to 0.23621. Re-extraction with more text lost consensus. Error returned to 0.96394. The policy recomputes the accepted set each round. It can discard good evidence and has no access to the true score that would tell it to restore that change.
* **Task 174 accounts for the entire incremental asking gain.** The local reader saw a supporting maintenance report in R1. The transport reply supplied dates from a distractor. The combined stop drove the forecast to zero at 08:00 and reduced error from 0.43264 to 0.14229. The second answer made no difference. That gain cannot validate the source chain.

After replay, inspect the saved decisions, cited passages and previously released scores with these commands.

```sh
python -m public.acquisition.walkthrough task_189
python -m public.acquisition.walkthrough task_193
python -m public.acquisition.walkthrough task_174 --arm ask
```

## Did the questions help?

| Arm | Taps | Wrong desk | Unsure | Distractor reply | Repeated | New kept | New support | Resolved | Positive reward | Gain/tap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ask | 160 | 60 | 6 | 113 | 47 | 7 | 2 | 2 | 0 | +0.001815 |
| prior | 197 | 64 | 5 | 142 | 68 | 14 | 5 | 2 | 0 | +0.001474 |
| fixed | 195 | 60 | 3 | 153 | 73 | 12 | 4 | 2 | 0 | +0.001489 |

The learned asking policy (a contextual bandit, described below) spent 160 taps, 35 fewer than the fixed rule that always takes the highest prior value. All three routing policies produced byte-identical final forecasts on all 99 tasks. A wrong desk held no local supporting document. A distractor reply is counted even when its sender held another relevant file. Repeats refer to files already opened. Of seven newly selected replies, two were supporting. The two resolved links on tasks 184 and 232 were already present after local reading. The taps added zero fully supported links. Task 174 belongs to the same block as task 189.

The asking arm recovered 12.6% of the stack gain at 1.62 taps per task. The first search had already recovered 9.0%. The final two rounds added 0.00293 per task, or 0.001815 units of scaled CRPS per tap, counting misses. That works out to about 2.24 percentage points of recovery per extra tap per task. The first tap produced the entire change. Its interval touches zero. No held-out answer earned a positive historical replay reward. The per-tap score gain and the 0.002 training charge have different denominators. They cannot be subtracted to claim a net benefit.

## Learning curve and ablations

![Final held-out score by number of design blocks used for fitting](../public/acquisition/release/learning.svg)

| Blocks | Tasks | Listen | Full gain 95% interval | Ask | Full gain 95% interval | Taps/task |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 0.278096 | [-0.01141, +0.00127] | 0.283613 | [-0.00402, +0.00142] | 1.99 |
| 11 | 24 | 0.292533 | [-0.00024, +0.03214] | 0.286080 | [-0.00058, +0.00383] | 1.17 |
| 22 | 52 | 0.281266 | [-0.00430, +0.00178] | 0.283613 | [-0.00402, +0.00142] | 1.30 |
| 43 | 100 | 0.282117 | reference | 0.284674 | reference | 1.62 |

All fits used nested design prefixes. Full gain is the reduction from each prefix to the 43-block policy. Both zero-block arms performed slightly better on average than the full fit. There is no reliable improvement with more training. The zero-block arm still shares the manually developed prompts, clock rules and search heuristics.

| Variant | Full arm | Variant sCRPS | Full gain | 95% interval | Draws | Repairs | Effects |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ai | pool | 0.292006 | +0.009890 | [+0.00000, +0.03158] | 853 | 221 | 4 |
| uncapped | pool | 0.278976 | -0.003141 | [-0.00998, +0.00009] | 859 | 229 | 8 |
| one | pool | 0.282441 | +0.000324 | [-0.00088, +0.00177] | 282 | 222 | 11 |
| five | pool | 0.282116 | -0.000001 | [-0.00000, +0.00000] | 1410 | 223 | 5 |
| no_history | pool | 0.282170 | +0.000053 | [+0.00000, +0.00018] | 852 | 223 | 7 |
| no_corroboration | pool | 0.282117 | +0.000000 | [+0.00000, +0.00000] | 856 | 224 | 6 |
| no_cards | pool | 0.288063 | +0.005946 | [-0.01033, +0.02901] | 715 | 175 | 13 |
| fixed | ask | 0.284674 | +0.000000 | [+0.00000, +0.00000] | 790 | 185 | 17 |
| prior | ask | 0.284674 | +0.000000 | [+0.00000, +0.00000] | 794 | 187 | 17 |

Positive full gain favors the complete policy. `uncapped` removes only the historical need threshold. It leaves the score cap in place. The cap kept 21 of 297 candidate historical windows, of which four matched the 40 positive weak labels. Sixteen tasks had at least one false historical card under this proxy. The equal-block rate was 16.2%, against 92.7% without the cap and 7.1% for AI alone. The AI-only detector kept five windows and missed all proxy positives. Suppressing almost every need can look safe while missing important incidents.

Adaptive extraction used 852 draws plus 223 repair calls. Five draws per reading used 1,410 plus 223 repairs and gave essentially the same error. Switching off corroboration produced identical final paths on every task. The individually positive differences versus AI alone and versus one draw do not have strictly positive lower confidence bounds. The ablations do not identify a universally superior recipe.

## Forecasting controls

| Control | Candidate | Gain | 95% interval | Equal block gain | Relative | W/L/T |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| timesfm | stack | +0.080951 | [+0.04007, +0.12173] | +0.052352 | 27.5% | 30/7/62 |
| tirex | stack | +0.117212 | [+0.01382, +0.26981] | +0.086724 | 35.4% | 60/39/0 |
| direct_none | stack | +0.055505 | [+0.00991, +0.09751] | +0.034008 | 20.6% | 61/38/0 |
| dated_gold | stack | +0.077675 | [-0.00012, +0.16146] | +0.038567 | 26.6% | 51/48/0 |
| direct_gold | stack | +0.051052 | [-0.00270, +0.09927] | +0.016214 | 19.3% | 64/35/0 |
| stack | loop/gold | +0.012419 | [+0.00433, +0.02045] | +0.006599 | 5.8% | 10/6/83 |
| loop/dated_control | loop/dated | -0.045803 | [-0.17300, +0.05828] | -0.029866 | -15.2% | 57/42/0 |

Claim 1 required a relative improvement of at least 5% over the strongest no-context control with a positive lower bound, and a point score no more than 0.01446359 above the strongest supplied comparator. Both design leaders and stronger observed controls were checked. Compact direct prompting led the held-out controls at 0.26945 with history and 0.26500 with supplied evidence. The stack reached 0.21394. The result passes a local point-tolerance test. The intervals versus both gold comparators include zero. It establishes neither statistical equivalence nor reproduction of the published agents. Compact direct with history alone also beat the final pooled listener on average.

The frozen reader applied 43 effects in 37 tasks and linked 48 of 316 non-background items. It rejected 99 operations, including 75 unresolved clocks. The new supplied reader applied 41 effects in 38 tasks, linking 58 non-background items and joining 22 timing and size sources. It applied 19 corrections, 15 excursions and seven stops. The improvement of 0.01242 over the frozen reader survived every single-block omission. On design it was only 0.00219 [−0.00852, +0.01029]. The final supplied-evidence result supports a better reader under privileged access. It provides little assurance that search will supply equally usable evidence.

With timestamps, direct prompting on recovered documents reached 0.34786 versus 0.30205 for the matched history control. Recovered context hurt the mean despite helping 57 tasks. The recovered and history runs respectively yielded 2,299 of 2,698 and 2,298 of 2,689 valid draws, without complete failures. Each aimed for 25 valid draws per task. To fit the 100-path joint API, valid draws repeat in order with indices floor(i × valid / 100). This gives unequal weights on 12 and 11 tasks and shifts at most 5.46% and 3.81% of probability mass. The original held-out history score was 0.30134. On design the unexpanded recovered/history error pair was 0.35306/0.36175 versus 0.35313/0.36164 expanded. No second held-out scoring was run. The review agent also fell back on 38 history and 32 supplied tasks. All failures stayed in the comparison.

### Work and cost

| Arm | Document exposures | Extraction draws | Repairs | Calls | Input tokens | Output tokens | Receipt value |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| pool | 1752 | 852 | 223 | 1469 | 2,769,702 | 183,907 | $0.7452 |
| open | 1782 | 973 | 260 | 1629 | 3,473,963 | 293,182 | $0.7558 |
| local | 1539 | 830 | 214 | 1419 | 2,720,888 | 186,213 | $0.6897 |
| chat | 1539 | 773 | 229 | 1377 | 2,697,420 | 177,925 | $0.6901 |
| ask | 748 | 704 | 165 | 1221 | 1,745,423 | 115,875 | $0.4193 |
| fixed | 786 | 790 | 185 | 1365 | 1,933,984 | 131,124 | $0.4576 |
| prior | 786 | 794 | 187 | 1371 | 1,941,662 | 131,518 | $0.4582 |

Logical arm costs charge each use at its recorded value, including cache hits. Shared requests are paid once. There were **38,551 new usage receipts totaling $13.687614**, including design pilots, 80 hidden cases, the controlled variants and $1.710779 for new stack inputs. The earlier stack design cost $1.876435 and was reused. These are recorded prices, excluding any unreceipted failures or retries, local compute and assistant overhead. They are not an invoice.

## Can a store answer improve an order?

A separate [FreshRetailNet extension](../public/acquisition/retail-protocol.md) replaced the stack's same-hour averages with the DLinear recovery method in [Wang et al., §4](https://arxiv.org/html/2505.16319v1). This is one of their evaluated imputers. Their strongest reported recovery method was TimesNet. We used the [authors' DLinear code](https://github.com/Dingdong-Inc/frn-50k-baseline/tree/8af694a09a5a427d1d50648d348c022565a781f2/latent_demand_recovery) for five epochs on all 150,000 month segments through 25 June 2024. The 50,000 store-product histories contributed three 30-day segments each, with 16 operating hours per day. One shared imputer learned from sales-only inferred masks, with an additional 20% random masking of visible sales during training. It received no stock labels. This changes mask availability from the paper. We kept the stack's pooled forecasting regression, so the results measure a different pipeline.

**Targeted questions marginally reduced error. An ordering benefit remains uncertain.** All rows cover the same 206,562 pair-days with no marked operating-hour stockout from 26 June to 2 July. Positive weighted percentage error (WPE) means excess forecasts. Order the nonnegative daily prediction. A unit short costs two and a leftover one. Divide cost by total observed units and multiply by 100. Costs are stylized, with no carryover or fees.

| Historical information | Taps | WAPE % | WPE % | Order cost per 100 units | All-day WAPE % | All-day order cost |
|---|---:|---:|---:|---:|---:|---:|
| Raw sales | 0 | 31.0057 | −0.2528 | 46.6349 | 34.3125 | 50.6642 |
| Inferred stops | 0 | 30.9820 | +4.7659 | 44.0901 | 34.6901 | 48.2350 |
| Targeted | 896 | 30.9666 | +4.7289 | 44.0855 | 34.6797 | 48.2433 |
| Random eligible | 896 | 30.9771 | +4.7538 | 44.0888 | 34.6865 | 48.2356 |
| All historical flags | Supplied | 30.8794 | +6.5011 | 43.0686 | 34.9690 | 47.5625 |

![Estimated in-stock reductions in error and ordering cost, with paired store intervals](../public/acquisition/release/retail.svg)

Targeted versus inference saved **0.0154 percentage points of WAPE** [0.0109, 0.0199] and **0.0046 cost units per 100** [−0.0020, 0.0115]. Intervals resample 898 stores together with their products and dates 10,000 times. The random comparator is one seeded draw. Both sets of intervals use inference as control. Here order cost equals (3 × WAPE − WPE) / 2, so higher forecasts reduce that cost at fixed WAPE. This is a fixed-loss sensitivity, with no separately observed replenishment outcome. The declared test required both lower bounds above zero. Only the full historical flags comparison cleared both, saving 0.1026 points of WAPE and 1.0215 cost units per 100. The previous stack week had in-stock WAPE 31.469% with inferred masks and 31.806% with all flags. The reversal shows how much the result depends on reconstruction. This week was already used in development.

The [policy](../public/acquisition/stock.py) asks once in each store with an eligible recent stop, 896 of 898. It prioritizes large reconstructed gaps that could plausibly be ordinary dry runs, using only historical sales and training covariates. It calls `stock_history` and `stock_acquire`, discards the latter's legacy mean-fill prediction and uses only its logged replies. Answers changed 431 historical pair-days, removing 2,521 flagged hours and adding 298. The [evaluator](../public/acquisition/stock_eval.py) saves all five predictions before opening the evaluation week and calls `score_stock_forecast`. No historical flag is exposed to the policy before its tap.

Reconstruction is retrospective inside each observed month and can use later hours in that month. It replaces marked hours even if an item sold before it went out of stock, so a recovered total can fall below observed sales. Refitting the pooled regression can affect unasked products. In-stock days select on availability. Actual demand during stockouts remains unknown. The all-day sensitivity uses censored sales and even reverses the sign of the targeted ordering effect. These data do not establish inventory savings.

[Full retail results and intervals](../public/acquisition/release/retail.json) · [Fitted matrices and attribution](../public/recordings/retail-loop) · [FreshRetailNet-50K, Dingdong-Inc](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

With the verified retail Parquet files in `build/retail`, replay using `python -m public.acquisition.stock_eval` then `python -m public.acquisition.figures`. With the public model environment, the optional refit uses the following commands. The first two require the public upstream repository. The Python step checks five file hashes before loading the original model and loss. A local NumPy projection computes the sales channel alone at replay. Its maximum difference on missing cells of a 256-segment training check was 0.00000136.

```sh
git clone https://github.com/Dingdong-Inc/frn-50k-baseline.git build/frn-base
git -C build/frn-base checkout --detach 8af694a09a5a427d1d50648d348c022565a781f2
build/models/env/bin/python -m public.acquisition.dlinear build/loop/refit.npz
```


## What ran at forecast time

Every policy gets the same dated history, issue boundary, future timestamps, series description and 100 marginal TimesFM 2.5 paths. The paths couple quantile ranks across time. They do not model a joint trajectory distribution. Context comes from detached document text or a reply. Supplied-evidence runs have the same released evidence as the earlier stack and omit the extra description, entity and variable. They run in a separate process.

### Going from an error to a question

[Diagnosis](../loop/detect.py) makes up to three rolling-origin forecasts inside history. Each fold spans at most one sixth of history, a maximum of 128 ticks and at most the larger of the forecast horizon and a period, subject to a two-tick minimum for the history-length term. The fold loss is empirical CRPS divided by mean absolute prefix demand or level. Votes ask whether misses persist outside the central 90% interval, seasonal phase or weekday already explains them, zeros, missing values or large residuals indicate a quality problem, aligned peers moved similarly, and a model judges the miss worth investigating. The peer input is optional and was absent here. These are diagnostics, including a model that can be wrong.

[Training](../public/acquisition/fit.py) groups tasks by the [v2 block rule](../public/protocol-v2.md) and takes nested prefixes ordered by hash. On training blocks, agreement, smoothed balanced accuracy against dated incident mentions and an exact-duplicate penalty determine the weights. This adapts the agreement idea from [Weaver, §4.2.1](https://arxiv.org/html/2506.18203v1#S4.SS2.SSS1). It does not identify verifier independence or correct all shared errors. Only 39 of 300 design folds on 20 tasks matched the weak date-and-distortion rule. In the 11, 22 and 43 block fits, positives came from 3, 5 and 12 training blocks.

Every third block by rank calibrates the historical threshold, giving 4, 8 and 15 calibration blocks. For each task, take the highest score on any negative fold. For a threshold, a block's loss is the fraction of tasks whose maximum exceeds it. Choose the smallest threshold with (1 + sum of block losses) / (1 + number of calibration blocks) ≤ 0.25, or suppress all historical cards. This uses the bounded-loss correction in [Angelopoulos et al., equation 4 and theorem 1](https://arxiv.org/pdf/2208.02814#page=2). Its exchangeability assumption is doubtful here. The data are related, the incident labels are proxies and the rules were developed on design. The calculation concerns the expected block-average fraction of tasks with any false historical card under that proxy. It says nothing about false discovery rates, forward needs, source truth or forecast utility.

The model proposes a forward question even on an uneventful history. A card names the series, entity, variable, clock window, expected effect class, answer needed and search terms. A historical card ranks by normalized missed loss times the verifier score. The forward card ranks by forecast dispersion relative to the historical scale with a floor of 0.05. These values prioritize investigation. They have no monetary calibration. The policy diagnoses once at issue, then revises the current question and replays candidate repairs on observed prefixes. It does not run the identical unchanged-history detector again at every step.

### Finding a source and checking it

[Search](../loop/search.py) indexes content hashes. The pooled condition searches the [paper's shared collection](https://arxiv.org/html/2605.27904v2#S4.SS1) of 10,342 documents, including documents from other splits. Two duplicates collapse to 10,340 distinct texts. The corpus has no reliable publication-time filter. The pooled worker also constructs the local list but the pooled policy receives only the shared index. The evaluator's answer channel and the worker share a process. This is transductive retrieval. A local search restricts the index to one task. Ranking combines term rarity, entity, variable, window and clock matches. Card ranking favors specific, actionable quantities. A DeepSeek V4 Flash planner and DeepSeek V4 Pro reader get at most three searches of six documents each. The reader can keep three per step. A suggested causal link guides the next query. Only cited source text can supply effect fields.

| Distractor | What can reject it | What can still pass |
|---|---|---|
| Different entity | Name, identifier and entity-word overlap | Similar entities or an adjacent subject in a long report |
| Different variable | Variable aliases, quantity units and nearby words | The right words attached to a different quantity |
| Irrelevant | Event or timing cues and the reader's selection | A plausible event with no real effect |
| Wrong window | Explicit date intersection and executable scope | Undated text, ambiguous endpoints and recurrence |
| Counterfactual history | Observed zeros, direction, dispersion, drift and replay | A plausible distortion with little or no untreated history |

[Extraction](../loop/extract.py) alternates two prompts, pairing one with DeepSeek V4 Flash and the other with Qwen 3.8 Flash. A malformed initial operation gets one chance to repair with the errors. The adaptive arm starts with one draw, expands to three for validation errors or potentially material evidence including a multi-tick effect, and to five on unresolved votes. A single-draw arm may still repair. A valid ballot needs support from a majority for each numerical field. A competing value or scope among validated ballots vetoes the operation even if it loses the vote. The whole accepted combination must have appeared together. A conflict can prompt a follow-up. Unconfirmed model sizes cannot change a forecast. Agreement concerns execution fields, so citations can differ across agreeing ballots. Shared failure modes remain, and pairing family with prompt confounds their contributions.

The [clock](../loop/clock.py) normalizes supported dates, times and number words. The reader can link one source for magnitude and another for dates. [Scope checks](../loop/verify.py) reject some negations, hypothetical changes and unrelated quantities. Approximate or open-ended single-source claims can require another inferred desk with matching scope, units and direction. An additional deterministic join looks for a uniquely dated cumulative calibration incident with an unambiguous per-step rate and matching history. It can use the incident's own rate or two agreeing reports. Reports and inferred desks need not be independent. These lexical rules cannot prove entailment. For example, a future sales sentence containing “will not increase by 20%” can evade the negation check if the model proposes an increase. An accepted magnitude may still describe a different event, baseline or unit. Conservative checks can throw away true changes. A question about a possible cause is never itself a citation.

[Closing the loop](../loop/close.py) drops a masked prefix, interpolates other gaps, or subtracts a supported drift. Each replay truncates before interpolation and tests untreated ticks. Proposals already saw all available history, including those ticks, so the replay veto is a heuristic. A negative mean replay gain rejects the proposed history repairs as a group. A repair without testable ticks can survive. Future changes cannot be backtested against the future. The shared [effect executor](../effects.py) applies accepted stated changes including bounds. Unsupported sizes, qualitative directions and unsupported shapes abstain. Trust uses signs of block-level design improvements with four prior successes, by effect type and inferred desk. Each applied category gets credit for the whole task's change. The smallest type × desk weight scales the entire forecast change. This confounds contributions and gives unseen categories full trust. It estimates broad classes, without learning specific human identities.

### Messages, people and cost

[Chat and custodians](../public/acquisition/people.py) are simulations. The chat transformation adds an exchange, splits lines and sentences and uses a closed set of contractions and phrase substitutions. Every retained span, protected name, date, number and turn order is checked. The design corpus has 4,979 approved edits across 3,674 documents. In 989, only framing or segmentation changes. This tests a controlled rewrite. It cannot certify semantic equivalence in the wild or establish performance on actual conversations.

Every task's files, including distractors, are assigned to inferred desks from text. The worker sees a roster and can ask each person once. The evaluator selects a short contiguous excerpt from that person's own files, or returns no answer. Missing surrounding sentences can hide qualifications. Tokenization can drop standalone numeric identifiers, so a shop number alone may fail to constrain a reply. Asking starts with one local search and can spend two taps on the same collection. An unanswered tap costs the same. A positive overall recovery can come entirely from the initial search.

The [contextual bandit](../loop/ask.py) combines a value prior, role matches and a ridge regression fitted to the residual reward from randomized design logs. Reward is the change in nonnegative replay gain minus 0.002 per interruption. A future-only answer incurs the cost. The set of testable ticks can change. All 198 training taps together earned −0.396, exactly the sum of interruption charges. No tap received positive net reward. The fit primarily adjusts the prior and stopping behavior. There is no evidence here of learning which answers will improve the forecast. Exploration mixes a softmax distribution with 15% uniform sampling while any predicted value is positive. Each trace records all candidate features, estimates, probabilities and the selected action. These permit limited comparisons at the same reached states. They cannot identify the effect of a different stopping rule. The fixed rule greedily uses the prior and the randomized prior keeps exploration without the learned residual.

### Comparisons and limits

The open agent plans and revises its own query without need cards or acquisition verifiers. It uses the same planning and reading models, corpus and search budget. Both sides share the checked output format, voting, repair and numerical executor. The open agent skips the extra scope, corroboration, history-replay and trust gates. The comparison fixes opportunities. Tokens and total calls can differ. The card ablation retains the other gates but changes planning, ranking, filtering and prompt together. The AI-only ablation uses its own calibration threshold. Switching off history agreement leaves the independent replay veto in place. Switching off corroboration also removes the special drift join.

[Tang et al., Table 3](https://arxiv.org/html/2605.27904v2#S5.T3) report these percentages across 279 tasks. Their [semantic matching and source-link scoring](https://arxiv.org/html/2605.27904v2#A8.SS1) differ from our post-run role counts. The table gives context only.

| Published system | Evidence recall | Supporting document recall | Distractor avoidance |
|---|---:|---:|---:|
| B2Future | 3.3 | 7.0 | 22.7 |
| DrBench | 3.4 | 9.7 | 28.8 |
| Retrieval | 3.9 | 9.9 | 21.0 |
| OpenDR | 4.3 | 9.7 | 23.9 |
| Codex | 27.9 | 50.6 | 42.3 |

## Keeping evaluation out of prediction

[Export](../public/acquisition/inputs.py) runs on the evaluator side. A worker gets only an immutable series with past values and two clocks, profile fields, text and content hashes. It gets no benchmark ID, file order, original role, target array, answer key or raw archive member. The original task places supporting documents first. Sorting by hash removes this signal. The gold references use their own files and process. The design trainer alone joins labels to fit parameters. The evaluator joins document roles after forecasting and computes round scores from a single joint release. The pre-score marker binds forecasts. A separate [trace manifest](../public/acquisition/release/trace-hashes.json) was added after release to check reporting inputs, rounding only audit floats to nine decimal places for cross-platform stability. The policy stops on its budget, empty search results, no available person or nonpositive estimated value.

[Tests](../tests/test_public_loop.py) check the allowlisted core imports and fields, poison evaluator values and supplied evidence, and run a real trace offline with the network blocked. The [prediction guard](../public/acquisition/guard.py) blocks reads of the raw benchmark, release, split, fit logs and unauthorized evidence files and blocks evaluator imports in the command. These are protections against accidental leakage. Python callbacks and an audit hook installed after imports are not a hostile-code sandbox. Transductive documents, hindsight in generated text, related histories and model training exposure remain possible sources of information. All 199 development tasks had already been scored in earlier work. The new split protects only against further outcome-driven selection before this release.

## Reproduction and attribution

Start from the repository root with its NumPy environment and the verified Dr-CiK archive at `build/Dr-CiK_public.tar.gz`. The optional first command downloads and verifies the pinned archive if it is missing. All later commands use local recordings. Reproduction includes recomputing the original stack design files, fitting the prefixes, generating the hidden draft locally and matching every released forecast digest. It does not invoke joint scoring again.

```sh
python -m public.data
python -m public.acquisition.replay > build/acquisition-replay.log
python -m public.acquisition.tables
python -m public.acquisition.figures
```

[Protocol](../public/acquisition/protocol.md) · [Named forecasts](../public/acquisition/arms.json) · [Frozen source and policy hashes](../public/acquisition/SHA256SUMS) · [Joint input hashes](../public/acquisition/release/heldout-inputs.json) · [Original joint result, compressed](../public/acquisition/release/heldout.json.gz)

The original [stack recordings](../public/recordings/v2) are unchanged. [Held-out stack inputs](../public/recordings/stack-heldout) and [acquisition receipts and arrays](../public/recordings/loop) have separate manifests. Numerical recordings are sufficient for replay. Checkpoint terms still apply to rerunning the models, including the restricted TiRex comparison. See [the base implementation](../public/pretrained.py).

The [Dr-CiK release](https://huggingface.co/datasets/ServiceNow/Dr-CiK/tree/00fbe820ff7a221e4aca71883219ef27f8223050) © 2026 ServiceNow, Inc. is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Tang et al.](https://arxiv.org/abs/2605.27904) and the [benchmark attribution](../public/benchmarks.md#attribution-and-contamination) identify the source and underlying terms. Adaptations include hashing and pooling documents, controlled chat rewrites, excerpts, model decisions, source links, forecasts and local scores.
