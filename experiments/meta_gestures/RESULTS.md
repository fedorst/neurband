# On-band gesture decoder: student ladder on Meta's discrete_gestures data

Date: 2026-11-19. Data: Meta's 3-participant subset (`--small-subset`, users 000, 001 and 002).
Every number below comes from that subset and runs on a CPU. Rows b to f are trained on
these three people and tested on held-out stages of the same three people, so they are
personalized models. They say nothing about how well a model works on a new person, and the
last section explains how the full-data run on Modal answers that question.

## Setup

- Meta's code is at github.com/facebookresearch/generic-neuromotor-interface, commit `b6bf250`, cloned to
  `~/emg_src`. The data is in `~/emg_data` (1.1 GB) and the released checkpoint in `~/emg_models`.
  None of these are in the repository.
- The Python environment is the `pyproject.toml` in this folder, run with `uv run`. It uses CPU torch 2.15.
- All three subset participants belong to Meta's test split in `discrete_gestures_corpus.csv`.
  The released checkpoint has therefore never seen them.

## Step 1: the released checkpoint reproduces Meta's result

Meta's test procedure gives one pooled partition per participant, sigmoid outputs at 200 Hz,
`compute_cler`, and the mean over participants (`eval_teacher.py`). The teacher is run in
120 s chunks with its LSTM state carried over. On a 30 s piece its output differs from Meta's
single forward pass by at most 7e-6.

| Participant | CLER | Prompts | Minutes |
|---|---|---|---|
| user 000 | 0.133 | 1900 | 39.6 |
| user 001 | 0.111 | 1181 | 28.6 |
| user 002 | 0.116 | 1900 | 42.3 |
| Mean | 0.120 | | |

Meta reports a CLER of 0.16 to 0.18 for this model. Their README says the released numbers
vary with which test participants are sampled. These three people score better than the
published average. The gap was not investigated further, because the pipeline matches Meta's own code to
within 7e-6 and the gap points in the favourable direction.

## Held-out data for the ladder

Each participant has a single session (`dataset_000`), so no split by session or donning is
possible. The held-out set is two whole stages per participant, the same for every row:

- the stage `pinch_release_thumb_swipes_static_arm_in_front`, which contains all 9 gestures
  (468 events over the 3 participants: 72 of each press and release, 36 of each thumb gesture);
- the `null` stage closest to 120 s long (6.0 minutes over the 3 participants), which has no
  prompts and is used for false detections.

Training uses the rest of each recording (96 minutes) and leaves a 4 s margin around the
held-out stages. Practice stages contain gestures without prompts, so in those stages, and in
gaps between stages, the loss uses only the teacher targets. The other `null` stages are trained as
negatives. Every model runs causally over the whole recording, and only the held-out
intervals are scored.

The metrics in the table are defined as follows.

- CLER is Meta's balanced classification error rate, computed from the confusion counts of all
  three participants pooled. Pooling gives more stable numbers with this few thumb events. The
  95 % interval comes from bootstrapping events. Differences inside that interval should be read
  as no difference. CLER ignores missed events, so there is a separate column for them.
- The column "missed" is the share of the 468 prompts that no detection was matched to.
- The column "false/min" counts detections in the held-out `null` stages, per minute. A device-side
  state machine is applied first: a release counts only after a press of the same finger,
  because Meta's release outputs are untrained outside that state.
- The column "MMAC/s" counts multiply-adds per second while the model runs. Students run at 50 tokens per
  second and the teacher at 200 outputs per second.
- The column "delay" is the median time from the prompt to the matched detection. Meta's targets sit 80 to
  120 ms after the prompt, so most of this delay comes from the label definition. The
  compute time per token on the band is estimated below.

## Models

Every student reads raw EMG `x: [B, C, T]` at 2 kHz, with C = 16 or 8.

- The embedding applies Meta's Reinhard compression `64x / (32 + |x|)` and cuts the signal into
  tokens of 20 ms, giving `[B, T/40, C*40]` (each token is a `[16, 40]` patch flattened to 640 values).
  Each token then goes through `Linear(640, 96)`, ReLU, `Linear(96, 96)` and LayerNorm, giving `[B, N, 96]`.
  The ReLU step matters: without it, a 1,500-step run reached a CLER of 0.55, and with it 0.32.
- The GRU student is a 4-layer GRU with d = 96, followed by LayerNorm and `Linear(96, 9)`, giving
  logits `[B, 9, N]`.
- The transformer student has 4 pre-LN blocks with d = 96, 4 heads and a feed-forward width of 192. Its
  attention is causal and banded, so each token sees the previous 32 tokens (640 ms), and it uses
  ALiBi relative positions. With this design a 32-token key/value cache per layer streams
  exactly what training saw. The receptive field is 125 tokens (2.5 s).
- The TCN student has 6 residual blocks. Each block is a causal `Conv1d(96, 96, k=3)` with
  dilations 1, 2, 4, 8, 16 and 32, followed by ReLU and a 1x1 `Conv1d(96, 96)`. The head is
  `Conv1d(96, 9, 1)`. Its receptive field is 127 tokens (2.5 s). Its body uses only convolution, ReLU and
  addition, which are on the Axon NPU's operator list. The embedding's compression and LayerNorm,
  and whether Axon accepts dilated convolutions, still need checking with the Axon compiler.
- The teacher is Meta's `DiscreteGesturesArchitecture`: compression, then `Conv1d(16, 512, 21, stride 10)` and
  ReLU, giving `[B, 512, T/10]`. These go through LayerNorm, a 3-layer LSTM with 512 units and LayerNorm, then
  `Linear(512, 9)`, giving `[B, 9, T/10]` at 200 Hz.

Training ran for 6,000 steps with batches of 32 windows of 4 s each. The optimizer was AdamW
with a one-cycle learning rate peaking at 2e-3. The augmentation rotated the channels by up to
±2 electrodes and applied a random gain of ±15 %. The loss was `(1 - α) · BCE(labels, release-masked) + α · BCE(teacher)`,
where the teacher's 200 Hz logits are max-pooled onto the token grid. Row b uses α = 0 and rows c
to f use α = 0.5. `test_models.py` checks causality (changing future samples leaves past outputs
unchanged). It also checks that the chunked streaming run equals one full pass for each student, and that
the hand-written int8 GRU equals `nn.GRU` when rounding is turned off.

## Results

All rows use the same 468 held-out events and 6.0 null minutes.

| Step | Model | CLER (95 % interval) | Missed | False/min | Params | MMAC/s active | Delay |
|---|---|---|---|---|---|---|---|
| a | Teacher, as released (200 Hz) | 0.151 (0.11 to 0.19) | 32 % | 1.0 | 6.48 M | 1,294 | 85 ms |
| a | Teacher, max-pooled to 50 Hz | 0.142 (0.10 to 0.18) | 32 % | 1.0 | 6.48 M | 1,294 | 98 ms |
| b | GRU, labels only | 0.326 (0.26 to 0.39) | 42 % | 31.3 | 0.296 M | 14.6 | 99 ms |
| b | Transformer, labels only | 0.272 (0.21 to 0.33) | 40 % | 32.8 | 0.371 M | 19.6 | 94 ms |
| b | TCN, labels only | 0.202 (0.15 to 0.25) | 31 % | 39.7 | 0.294 M | 14.6 | 99 ms |
| c | GRU, distilled | 0.184 (0.13 to 0.24) | 48 % | 21.3 | 0.296 M | 14.6 | 98 ms |
| c | Transformer, distilled | 0.175 (0.11 to 0.24) | 51 % | 17.7 | 0.371 M | 19.6 | 99 ms |
| c | TCN, distilled | 0.179 (0.13 to 0.23) | 45 % | 25.8 | 0.294 M | 14.6 | 98 ms |
| d | GRU, distilled, int8 | 0.209 (0.15 to 0.26) | 48 % | 21.3 | 0.296 M | 14.6 | 98 ms |
| d | Transformer, distilled, int8 | 0.183 (0.12 to 0.25) | 51 % | 17.7 | 0.371 M | 19.6 | 99 ms |
| d | TCN, distilled, int8 | 0.179 (0.13 to 0.24) | 46 % | 25.5 | 0.294 M | 14.6 | 98 ms |
| e | TCN int8 + learned gate (p > 0.7), awake 60 % | 0.183 (0.13 to 0.24) | 50 % | 28.0 | 0.294 M + 0.0006 M | 2.6 to 4.1 average at 10 to 20 % activity | 96 ms |
| e | TCN int8 + energy gate (6x floor), awake 64 % | 0.218 (0.16 to 0.28) | 52 % | 26.2 | 0.294 M | same | 98 ms |
| f | TCN, distilled, 8 channels | 0.243 (0.19 to 0.30) | 43 % | 27.0 | 0.264 M | 13.1 | 96 ms |
| f | TCN, distilled, 8 channels, int8 | 0.240 (0.18 to 0.29) | 42 % | 27.3 | 0.264 M | 13.1 | 98 ms |
| f | GRU, distilled, 8 channels | 0.207 (0.16 to 0.26) | 46 % | 22.5 | 0.265 M | 13.1 | 98 ms |
| | TCN, distilled, leave one participant out | 0.541 (0.43 to 0.64) | 73 % | 7.5 | 0.294 M | 14.6 | 104 ms |

Per-class counts and errors for every row are in `results/<row>.json`, and `uv run python show.py -v` prints them.

### What the rows show

- The teacher loses nothing when its output is pooled onto the student's 20 ms grid (0.142
  against 0.151, inside the interval). The 50 Hz output rate is therefore not a limit.
- Distillation lowers CLER for all three students. The GRU goes from 0.33 to 0.18, the
  transformer from 0.27 to 0.18 and the TCN from 0.20 to 0.18. Distillation also lowers false detections. The
  label-only models reach a training loss of 0.003 and overfit the 96 minutes. Distilled
  students also inherit the teacher's misses: they miss 45 to 51 % of events, against 31 to 42 %
  for the label-only students and 32 % for the teacher.
- The three distilled students are indistinguishable on this data, because their intervals overlap almost completely.
- int8 post-training quantization costs nothing measurable for the TCN (0.179 against 0.179) or
  the transformer (0.183 against 0.175). The GRU moves from 0.184 to 0.209, which is still inside
  the interval. The weights are quantized per output channel, and the inputs of each matrix
  multiply are quantized with calibrated per-tensor scales. LayerNorm, sigmoid, tanh and softmax
  stay in float.
- The students make 18 to 26 false detections per minute on the held-out 120 s `null` stage. The
  teacher makes 1 per minute. On the null stages it trained on, the distilled TCN makes 24
  detections in 15.3 minutes (1.6 per minute, 9 of them in one 49 s stage). The 120 s null stage
  seems to be a different non-gesture activity, and it is held out for every participant, so no
  student saw that activity. The teacher saw it in 80 other people. This is the largest gap
  between student and teacher. The likely cause is the missing training data for that activity,
  but this is a hypothesis. One piece of evidence supports it: the leave-one-participant-out TCN
  trained on the other two people's 120 s null stages, and it makes 7.5 false detections per
  minute there. That model also misses 73 % of events, so it fires less overall. The full-data run tests that directly.
- Eight channels against 16: the 8-channel TCN scores 0.243 against 0.179. The two intervals overlap
  only at their edges. The 8-channel GRU scores 0.207 against 0.184, which is inside the interval. With 3 people the data
  suggests that 16 channels help, mostly on thumb_click and index_press, but it cannot measure by how
  much. Both 8-channel models are better than any label-only 16-channel model.
- Leave one participant out trains the TCN on 2 people and tests it on the third. It scores CLER 0.54
  and misses 73 % of events. A model trained on two people does not transfer to a third, which
  is the expected result and the reason for the full-data run.

### Activity gate (step e)

- The energy gate computes the mean |x| over 16 channels and 40 samples for each token (640 additions).
  It wakes when this value exceeds k times the participant's 10th-percentile training energy, and
  it stays awake for a hangover of 0.5 or 1 s.
- The learned gate is a 32 → 16 → 1 MLP on per-channel log energies (current token and the mean of the
  last 5 tokens). It costs 528 multiply-adds, 640 additions and 16 logarithms per token, and it
  was trained to be on within 300 ms of a prompt.
- On wake, the student starts from zero state and reads a pre-roll buffer first.

| Gate | Pre-roll | Awake, whole recording | Awake, held-out gesture stage | Missed | CLER |
|---|---|---|---|---|---|
| none | | 100 % | 100 % | 46 % | 0.179 |
| learned, p > 0.5 | 400 ms | 79 % | 94 % | 46 % | 0.188 |
| learned, p > 0.7 | 400 ms | 60 % | 73 % | 50 % | 0.183 |
| energy, 4x | 400 ms | 78 % | 96 % | 46 % | 0.183 |
| energy, 6x (hangover 0.5 / 1.0 / 0.5 s) | 300 / 400 / 500 ms | 52 / 64 / 57 % | 60 / 78 / 68 % | 57 / 52 / 55 % | 0.21 / 0.22 / 0.20 |
| energy, 8x | 400 ms | 49 % | 48 % | 68 % | 0.219 |
| energy, 16x | 400 ms | 18 % | 11 % | 90 % | 0.315 |

The data cannot show a 10 to 20 % duty cycle, because in the gesture stages a prompt arrives
every 0.5 to 1.5 s. The 120 s null stages also keep the gate awake 76 % of the time, so they
are not rest. A gate set to sleep for most of this recording loses most onsets. A gate
that stays awake while the hand gestures loses at most 4 points of onsets with the learned
detector. The pre-roll length between 300 and 500 ms made no consistent difference. The GRU
behaves the same way: with the learned gate at p > 0.7 it misses 50 % against 48 % ungated.

The average cost for a hand that is active 10 to 20 % of the time is
`activity × 14.6 + 0.03 (gate) + wakes per minute × 20 tokens × 0.293 / 60` M multiply-adds per second.
With the 11 wakes per minute measured here that gives 1.5 to 2.9 + 0.03 + 1.1, which is 2.6 to 4.1 M multiply-adds per second.
Each wake processes the 400 ms buffer in one burst of 20 tokens, which is 5.9 M multiply-adds and 46 to 120 ms on the
M33 (estimated below). The first gesture after a wake is therefore reported up to that much late.

### Detection threshold sweep

`sweep.py` scores three models at detection thresholds from 0.05 to 0.95 in steps of
0.025. All other rows in this file use Meta's threshold of 0.35. The models are the
teacher, the distilled int8 TCN, and the int8 TCN behind the learned gate (p > 0.7, 400 ms
pre-roll, 0.5 s hangover). Every threshold is scored on the same 468 held-out gestures
and 6.0 null minutes as above. A phantom command is a detection in the held-out null
stages that survives the release state machine. Two operating points are picked per
model:

- P1 is the threshold with the fewest misses plus wrong commands among those with at most 1
  phantom per minute (at most 6 phantoms in the 6 null minutes);
- P2 is the threshold with the fewest misses plus wrong commands, with no limit on phantoms.

Both points are chosen on the data they are scored on, which flatters them. The gate in this
sweep was retrained, so its row at 0.35 differs slightly from the gate table above. As a check, P1
was also chosen on two participants and applied to the third, once for each participant. That
row is labelled "P1, chosen on the other two".

![Misses against phantom commands per minute as the detection threshold varies](results/sweep.png)

The curve for each model starts at the lower right (threshold 0.05) and moves to the upper left as
the threshold rises.

| Model | Point | Threshold | Missed (of 468) | Wrong command (of 468) | Phantoms per minute | CLER (95 % interval) |
|---|---|---|---|---|---|---|
| Teacher | Meta's default | 0.35 | 150 (32 %) | 34 (7 %) | 1.0 | 0.151 (0.11 to 0.19) |
| Teacher | P1 | 0.20 | 113 (24 %) | 38 (8 %) | 1.0 | 0.145 (0.11 to 0.18) |
| Teacher | P1, chosen on the other two | 0.075 to 0.375 | 101 (22 %) | 40 (9 %) | 2.8 | |
| Teacher | P2 | 0.05 | 51 (11 %) | 45 (10 %) | 5.7 | 0.143 (0.11 to 0.18) |
| TCN int8 | Meta's default | 0.35 | 213 (46 %) | 35 (7 %) | 25.5 | 0.179 (0.13 to 0.24) |
| TCN int8 | P1 | 0.90 | 392 (84 %) | 2 (0.4 %) | 0.2 | 0.171 (0.00 to 0.25) |
| TCN int8 | P1, chosen on the other two | 0.875 to 0.90 | 387 (83 %) | 2 (0.4 %) | 1.0 | |
| TCN int8 | P2 | 0.05 | 84 (18 %) | 54 (12 %) | 93 | 0.184 (0.14 to 0.23) |
| TCN int8, gated | Meta's default | 0.35 | 233 (50 %) | 34 (7 %) | 28.3 | 0.177 |
| TCN int8, gated | P1 | 0.875 | 381 (81 %) | 2 (0.4 %) | 1.0 | 0.139 (0.00 to 0.18) |
| TCN int8, gated | P1, chosen on the other two | 0.875 to 0.90 | 384 (82 %) | 2 (0.4 %) | 1.0 | |
| TCN int8, gated | P2 | 0.05 | 130 (28 %) | 48 (10 %) | 102 | 0.174 (0.13 to 0.22) |

Missed and wrong commands per gesture at P1 and P2, written as missed / wrong:

| Gesture (prompts) | Teacher P1 | Teacher P2 | TCN int8 P1 | TCN int8 P2 | Gated P1 | Gated P2 |
|---|---|---|---|---|---|---|
| index_press (72) | 22 / 0 | 11 / 4 | 63 / 0 | 14 / 8 | 61 / 0 | 27 / 4 |
| index_release (72) | 7 / 0 | 4 / 0 | 44 / 0 | 4 / 0 | 44 / 0 | 18 / 1 |
| middle_press (72) | 19 / 1 | 11 / 3 | 67 / 1 | 20 / 6 | 63 / 1 | 19 / 7 |
| middle_release (72) | 21 / 7 | 2 / 2 | 43 / 0 | 3 / 0 | 42 / 0 | 15 / 0 |
| thumb_click (36) | 12 / 14 | 6 / 19 | 35 / 1 | 13 / 5 | 35 / 1 | 18 / 4 |
| thumb_down (36) | 9 / 0 | 6 / 0 | 36 / 0 | 11 / 5 | 36 / 0 | 12 / 5 |
| thumb_in (36) | 10 / 5 | 9 / 3 | 34 / 0 | 10 / 5 | 34 / 0 | 12 / 4 |
| thumb_out (36) | 6 / 9 | 1 / 12 | 34 / 0 | 4 / 10 | 32 / 0 | 5 / 9 |
| thumb_up (36) | 7 / 2 | 1 / 2 | 36 / 0 | 5 / 15 | 34 / 0 | 4 / 14 |

What the sweep shows:

- For these three people, Meta's threshold of 0.35 is higher than it needs to be. At 0.20 the
  teacher misses 24 % of gestures instead of 32 % with the same 6 phantoms in 6 minutes. When the
  threshold is chosen on the other two participants, phantoms rise to 2.8 per minute, because the
  two-participant choice for user 002 was 0.075. With 2 null minutes per person, a threshold
  chosen per person is unreliable.
- The student's phantom problem cannot be fixed by moving the threshold. To reach 1 phantom per minute the TCN must
  miss 84 % of gestures, and it misses every thumb gesture. At the teacher's P1 phantom rate
  the student misses 3.5 times as many gestures. The gate does not change this picture.
- P2 lands on the lowest threshold tested (0.05) for all three models, because P2 places no
  limit on phantoms. There the teacher misses 11 % with 5.7 phantoms per minute, and the
  students miss 18 to 28 % with 93 to 102 phantoms per minute.
- Thumb_click is the weakest gesture for the teacher at both points. At P1 it misses 12 of 36 and
  turns 14 more into another gesture, so only 10 of 36 thumb clicks produce a thumb click. Lowering the
  threshold to P2 cuts its misses to 6 but raises its wrong commands to 19. Most of its
  errors are confusions with other gestures. Thumb_out is the next weakest, with 9 to 12 wrong
  commands. The presses and releases at P2 lose at most 11 of 72 and are almost never wrong.
- Each count in the per-gesture table rests on 36 or 72 prompts from 3 people, and the null
  stage is 6 minutes long, so a single phantom moves the rate by 0.17 per minute.

### Data or capacity

This test checks whether more training data or a larger model would move the student closer to
the teacher. Two variants of the distilled TCN were trained and swept with `sweep_capacity.py`,
using the same thresholds as above:

- The null-rotation variant keeps d = 96 and trains one model per person (3 models). Each model is
  also trained on the other two people's held-out 120 s null stages, about 4 minutes of data, and
  is scored only on its own person. The held-out gestures and null minutes stay exactly as before,
  so this tests whether seeing the null activity in other people stops the phantoms.
- The wide variant uses d = 124 on the original split. At d = 124 the model has 0.467 M parameters (1.6 times the
  current TCN) and 473 KB of int8 weights, the widest under the 500 KB limit, and it needs 23.2 M multiply-adds per second.
- The double-width variant uses d = 192 on the original split. It has 1.05 M parameters (3.6 times the current
  TCN) and 1.06 MB of int8 weights, and it needs 52 M multiply-adds per second. It breaks both budgets and
  was run only to see whether more capacity helps at all. Its weights would still fit the nRF54L15's 1.5 MB of
  non-volatile memory.

All rows are int8 except the teacher.

![Misses against phantom commands for the teacher, the current TCN, the null-rotation TCN and the two wider TCNs](results/sweep_capacity.png)

| Model | Misses at 1 phantom per minute (threshold) | Phantoms per minute at 18 % misses (threshold) | At Meta's 0.35: missed, wrong, phantoms per minute |
|---|---|---|---|
| Teacher | 113 of 468, 24 % (0.20) | 2.5 (0.10) | 150, 34, 1.0 |
| TCN d = 96, current | 392 of 468, 84 % (0.90) | 93 (0.05) | 213, 35, 25.5 |
| TCN d = 96, other people's null added | 370 of 468, 79 % (0.85) | 91 (0.05) | 217, 31, 19.8 |
| TCN d = 124 | 376 of 468, 80 % (0.875) | not reached: at least 92 missed (20 %), at 74 per minute (0.05) | 207, 31, 18.3 |
| TCN d = 192 | 381 of 468, 81 % (0.875) | not reached: at least 100 missed (21 %), at 77 per minute (0.05) | 222, 27, 19.3 |

None of the variants moves the curve much. Adding the null activity from other people saves 22 misses
at 1 phantom per minute and cuts phantoms at Meta's threshold from 25.5 to 19.8 per minute. The
d = 124 model shifts the middle of the curve slightly to the left. The d = 192 model, with 3.6 times
the parameters, does no better than d = 124 (381 misses against 376 at 1 phantom per minute). All
the students stay far from the teacher.

Neither seeing the unseen null activity nor up to 3.6 times the capacity closes the gap. The remaining
suspect is the total amount of training data (3 people, 96 minutes), which only the full-data run can test.

### Size, memory and compute on the band

| Model | int8 weights + int32 biases | Streaming state | Sample buffer (500 ms, 16 ch, int16) | Compute per token on the M33 |
|---|---|---|---|---|
| TCN | 299 KB | 12 KB | 32 KB | 2.3 to 6 ms |
| GRU | 304 KB | 0.4 KB | 32 KB | 2.3 to 6 ms |
| Transformer | 386 KB | 24 KB (key/value cache) | 32 KB | 3.1 to 8 ms |
| Teacher | 6.5 MB | 3,072 LSTM values | | 50 to 130 ms per 5 ms output |

The compute time is an estimate and was not measured on hardware. It assumes 1 to 2.6 cycles per int8
multiply-add at 128 MHz. One cycle is half of the M33's dual-MAC peak. 2.6 cycles is the rate that the
50 M per second budget implies. A token arrives every 20 ms, so a student running continuously loads the CPU by
about 11 to 30 % (16 to 40 % for the transformer). The teacher would need about 1.3 G
multiply-adds per second, which is 10 to 26 times more than the core can deliver. Timing the int8 TCN with
CMSIS-NN on an nRF54L15 development kit would replace this range with a measured number.

## Chip recommendation

The chip choice is not settled. The distilled int8 TCN fits the nRF54L15 (the GRU performs
equally well). It needs 14.6 M multiply-adds per second while active, under the 50 M budget, and
its int8 weights take 299 KB, under the 500 KB budget. On 3 people, though, it is not usable: it
misses 84 % of gestures at 1 phantom per minute, against 24 % for the teacher (see the threshold
sweep). Up to 3.6 times the capacity did not change that. The full-data run decides whether the
small student gets close to the teacher; the rule is in "Full-data run on Modal". Meta's teacher
itself needs 6.5 MB of int8 weights read 200 times a second, which no nRF can hold; it would need a
Cortex-M55 with an Ethos-U NPU and several MB of on-chip SRAM. Its RAM use is about 50 KB
(state, a 500 ms buffer and scratch) of 256 KB. A student up to about 1.6 times larger would still fit both
limits, which leaves room if the full-data run asks for a wider model.

Nordic's documentation for the Axon NPU on the nRF54LM20B lists these accelerated operators: Conv1D and
Conv2D, depthwise convolution, fully connected layers, vector add, pooling, mean, slicing and
concatenation, with ReLU, ReLU6 and LeakyReLU as activations. Sigmoid, tanh and softmax run on the
CPU, and the pages name no recurrent or attention operators. So of the three students
only the TCN would run fully on Axon. The GRU would fall back to the CPU for every gate, and
the transformer for every softmax and activation-by-activation product. The LM20B is
needed only if the full-data run shows that a student must be several times larger than
these. In that case the student should be a TCN, so that Axon can run it.

Sources for the Axon operator list:
- [Nordic Developer Academy, Axon NPU](https://academy.nordicsemi.com/courses/nrf54l-series-express-course/lessons/lesson-3-peripherals-and-system-components/topic/axon-npu/)
- [Nordic DevZone, Meet the Axon NPU](https://devzone.nordicsemi.com/nordic/nordic-blog/b/blog/posts/meet-the-axon-npu)
- [nRF54LM20B product page](https://www.nordicsemi.com/Products/nRF54LM20B)

## Numbers that come from too little data

- Every CLER for rows b to f comes from 3 people. These models are personalized and tested on other stages of the
  same session. The thumb gestures have 36 events each, so a single thumb class error rests on
  about 15 to 30 detections. Each row was trained once with one seed, so the spread between seeds is not measured.
- The ranking of the three architectures and the 8 against 16 channel gap are inside the noise.
- The false-detection rates of the students depend on one held-out kind of null activity.
- The gate's duty cycle and wakes per minute reflect a recording in which the hand is busy most of
  the time.
- The leave-one-participant-out row is the only cross-person number, and it has 2 training people.

These conclusions should hold on more data: distillation helps, int8 is free for the TCN and the
transformer, the 20 ms grid costs nothing, and the costs and sizes are fixed by the
architectures.

## Fit check before the full-data run

`fit_check.py` scores the teacher and the float students on stages the students trained on: one
stage per person with all 9 gestures (468 prompts) and that person's 180 s null stage.

| Model | Misses at 1 phantom per minute (of 468) | Phantoms per minute at 18 % misses |
|---|---|---|
| Teacher | 258 | 9.3 |
| TCN d = 96 | 25 | 0.2 |
| TCN d = 192 | 1 | 0.0 |

On data they trained on, the students beat the teacher by a wide margin. The tokenization and
training recipe can represent the task, and the students memorize these 3 people instead of
generalizing. The gap on held-out stages therefore comes from the training data. The full-data run
tests whether 80 people close it.

The same script splits the distillation loss by output channel on training tokens. The two release
channels account for most of it: about 0.20 each against 0.004 to 0.024 for the other seven. Most of
that is the floor set by the teacher's own uncertainty (0.18). Meta trained the release outputs only
while a finger is pressed, so outside that state they are noise, and the students spent capacity
copying it. The full-data run masks the teacher loss on the release channels with the same mask as
the labels (`fulltrain.loss_fn`).

A TCN retrained locally with that mask (`h_tcn_maskrel`, d = 96, int8) lands on the same curve as
before. It misses 383 of 468 at 1 phantom per minute, against 392, and needs 103 phantoms per minute
to reach 18 % misses, against 93. At Meta's threshold of 0.35 it misses fewer gestures (181 against
213) but makes more phantoms (28.8 against 25.5 per minute), which is a move along the same curve.
Its CLER is 0.208 (95 % interval 0.15 to 0.27), against 0.179. The mask does not help on 3 people. The
full-data run keeps it, because it stops the student from copying outputs that carry no information.

## Full-data run on Modal: plan and decision rule (not launched)

`modal_ladder.py` with `fulltrain.py` trains on Meta's 80 train participants, chooses the detection
threshold and the checkpoint on the 10 validation participants, and reports on the 10 test
participants. Every row is a cross-person number. Only TCNs are trained: the GRU and transformer
tied with the TCN locally, and the TCN is the one Axon can run. The activity gate is dropped,
because it saves at most 1 to 2 mW while the AFE draws about 12 mW.

The primary metric is the int8 student's misses on the test participants at the threshold chosen on
validation for at most 1 phantom per minute. The secondary metrics are phantoms per minute on all
null stages of the test participants and Meta's CLER at 0.35 (mean over participants).

The rule for reading the result is fixed before launch. "Near" means misses within 1.5 times the teacher's.

| Outcome | Conclusion |
|---|---|
| d = 96 near the teacher | the nRF54L15 is enough |
| only d = 192 near the teacher | a bigger chip (an nRF54LM20B with a TCN on Axon, or an M55-class part) |
| both far, learning curve (10, 20, 40, 80 people) still falling | more people's data is needed, which the devkit has to collect |
| both far, learning curve flat | the student architecture or tokenization is the limit |

The rows run in priority order. Each one is resumable, so a budget stop keeps the earlier ones.

| Priority | Row | What it answers |
|---|---|---|
| 0 | Teacher on val and test | reproduction of the published CLER; stop if it is far off |
| 1 | TCN d = 96, 80 people | the main question |
| 2 to 4 | TCN d = 96 on nested subsets of 10, 20 and 40 people | the learning curve, and how many people the devkit should record |
| 5 | TCN d = 192, 80 people | whether capacity helps once data is plentiful |
| 6 | TCN d = 96, labels only | whether the teacher is still needed with 80 people |
| 7 | TCN d = 96, 8 channels | what 16 channels add, with about 10 times more thumb events |
| 8 | TCN d = 96, 80 people, second seed | how much a rerun moves the numbers |

The run happens in steps, cheapest first:

```
modal run modal_ladder.py::download            # CPU only, fills the volume (about 33 GB)
modal run modal_ladder.py::prepare             # GPU: teacher outputs and one compact file per person
modal run modal_ladder.py::probe               # GPU, well under $1: times each model size end to end
modal run modal_ladder.py::teacher             # CPU: row 0
modal run modal_ladder.py::ladder --budget 25  # rows 1 to 8 in order until the budget is reached
```

The probe prints seconds per step and a projected cost for every row before any real spend. The
`--budget` guard stops before a row whose projection would pass the budget. A workspace budget set in
Modal is the hard cap. Training batches are assembled on the GPU, and the training EMG (about 14 GB
as float16) stays on the GPU when it fits, so data loading does not dominate the cost. Each row stops
early when its validation loss has not improved for 8 epochs, and a row still improving at its last
epoch is marked inconclusive.

Earlier estimates of 10 to 13 GPU-hours assumed CPU-side batch assembly. The new pipeline should be
much cheaper, but the probe gives the real figure.

Personalization can be tested afterwards on the local CPU for free. The 3 subset participants are in
Meta's test split, so the full-data students have never seen them, and they can be fine-tuned on a
few minutes of each person and scored on held-out stages as before.

## Files

- `common.py`: data loading, teacher wrapper, CLER, null intervals.
- `models.py`: the three students, streaming runner, multiply-add counts.
- `ladder.py`: split, targets, training, scoring.
- `deploy_eval.py`: int8 simulation, size and memory figures, energy and learned gates.
- `eval_teacher.py`: step 1.
- `test_models.py`: short checks for causality, streaming and the int8 GRU.
- `rescore.py`: rescores every saved student with the final scorer.
- `fit_check.py`: the fit check and the per-channel loss split.
- `fulltrain.py`: the full-data pipeline (prepare, probe, rows, scoring), run by `modal_ladder.py`.
- `sweep.py`: the detection threshold sweep, writing `results/sweep.json` and `results/sweep.png`.
- `sweep_capacity.py` and `run_capacity_vs_data.sh`: the data-or-capacity test, writing `results/sweep_capacity.json` and `results/sweep_capacity.png`.
- `run_stage1.sh` and `run_stage2.sh`: the local ladder runs, about 3.5 h on 8 CPU cores.
- `modal_ladder.py`: the full-data run.
- `results/*.json`: one file per row.
- `logs/`: the training logs.
- The checkpoints are in `~/emg_models/students/`.
