"""Short checks: causality, streaming equals one full pass, sizes. Run: uv run python test_models.py"""
import torch
import models as M

torch.manual_seed(0)
for kind in ["gru", "tf", "tcn"]:
    for c in (16, 8):
        m = M.build(kind, c).eval()
        x = torch.randn(1, c, 40 * 300)
        y = m(x)[0]
        x2 = x.clone(); x2[..., 40 * 150 + 7:] += 5 * torch.randn_like(x2[..., 40 * 150 + 7:])
        y2 = m(x2)[0]
        assert torch.allclose(y[:, :150], y2[:, :150], atol=1e-5), kind  # tokens before 150 untouched
        assert not torch.allclose(y[:, 150], y2[:, 150]), kind  # token 150 sees the change
        s = M.run_stream(m, x[0], chunk_tokens=64)
        assert torch.allclose(s, y, atol=1e-4), (kind, (s - y).abs().max())
    print(kind, "params", M.n_params(M.build(kind)), "MAC/token", M.build(kind).macs_per_token(),
          "8ch params", M.n_params(M.build(kind, 8)))
print("ok")

# The hand-written GRU used for int8 simulation equals nn.GRU when rounding is off.
import deploy_eval as D
D_fq = D.fq
D.fq = lambda x, amax: x
m = M.build("gru").eval(); m.gru_amax = 1.0
x = torch.randn(16, 40 * 120)
assert torch.allclose(D.gru_int8_stream(m, x), M.run_stream(m, x), atol=1e-4)
D.fq = D_fq
print("int8 GRU path ok")
