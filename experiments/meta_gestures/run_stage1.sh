#!/usr/bin/env bash
# Rows b and c for all three students, in two parallel queues of 4 threads each.
set -u
cd "$(dirname "$0")"
E=${EPOCHS:-60}
q1() {
  uv run python ladder.py student --kind tcn --alpha 0.5 --epochs $E --name c_tcn > logs/c_tcn.log 2>&1
  uv run python ladder.py student --kind gru --alpha 0.5 --epochs $E --name c_gru > logs/c_gru.log 2>&1
  uv run python ladder.py student --kind tcn --alpha 0.0 --epochs $E --name b_tcn > logs/b_tcn.log 2>&1
  uv run python ladder.py student --kind gru --alpha 0.0 --epochs $E --name b_gru > logs/b_gru.log 2>&1
}
q2() {
  uv run python ladder.py teacher --name a_teacher > logs/a_teacher.log 2>&1
  uv run python ladder.py student --kind tf --alpha 0.5 --epochs $E --name c_tf > logs/c_tf.log 2>&1
  uv run python ladder.py student --kind tf --alpha 0.0 --epochs $E --name b_tf > logs/b_tf.log 2>&1
}
q1 & q2 & wait
ls results
