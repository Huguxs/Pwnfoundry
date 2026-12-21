import json
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError
from typer.testing import CliRunner

from pwnfoundry.cli import EXAMPLES, app
from pwnfoundry.config import CTFConfig, load_config
from pwnfoundry.modules import discover
from pwnfoundry.resolver import ResolveError, resolve
from pwnfoundry.theme import THEME_NAMES

runner = CliRunner()


@pytest.fixture(scope="module")
def registry():
    return discover()


def make_cfg(**kw) -> CTFConfig:
    base = {"name": "t", "type": "jeopardy", "challenges": [{"module": "web/sqli-login"}]}
    return CTFConfig.model_validate(base | kw)


def test_builtin_modules_load(registry):
    assert {
        "web/sqli-login", "web/lfi-viewer", "web/cmdi-ping", "web/ssti-greeting",
        "web/idor-invoices", "web/xxe-stock", "web/insecure-deser",
        "linux/suid-find", "linux/sudo-misconfig",
        "linux/cron-writable-script", "linux/capabilities",
    } <= set(
        registry
    )
    assert registry["web/cmdi-ping"].types == ["jeopardy", "boot2root"]
    assert registry["linux/suid-find"].types == ["boot2root"]


def test_examples_are_valid():
    for path in EXAMPLES.glob("*.yml"):
        load_config(path)


def test_same_seed_same_ctf(registry):
    cfg = make_cfg(challenges=[{"pick": {"category": "web", "count": 2}}])
    a = resolve(cfg, registry, seed=1)
    b = resolve(cfg, registry, seed=1)
    assert [(c.module.id, c.flag) for c in a] == [(c.module.id, c.flag) for c in b]


def test_flags_differ_between_seeds(registry):
    cfg = make_cfg()
    assert resolve(cfg, registry, 1)[0].flag != resolve(cfg, registry, 2)[0].flag
    assert resolve(cfg, registry, 1)[0].flag.startswith("PWNF{")


def test_pick_never_duplicates_fixed_module(registry):
    cfg = make_cfg(
        challenges=[{"module": "web/sqli-login"}, {"pick": {"category": "web", "count": 2}}]
    )
    ids = [c.module.id for c in resolve(cfg, registry, 3)]
    assert len(ids) == len(set(ids)) == 3


def test_pick_too_many(registry):
    cfg = make_cfg(challenges=[{"pick": {"category": "web", "count": 99}}])
    with pytest.raises(ResolveError, match="only"):
        resolve(cfg, registry, 1)


def test_type_mismatch(registry):
    cfg = make_cfg(challenges=[{"module": "linux/suid-find"}])
    with pytest.raises(ResolveError, match="does not support"):
        resolve(cfg, registry, 1)


def test_boot2root_orders_stages_and_needs_foothold(registry):
    cfg = make_cfg(
        type="boot2root",
        challenges=[{"module": "linux/suid-find"}, {"module": "web/cmdi-ping"}],
    )
    assert [c.module.meta.stage for c in resolve(cfg, registry, 1)] == ["foothold", "privesc"]
    with pytest.raises(ResolveError, match="foothold"):
        resolve(make_cfg(type="boot2root", challenges=[{"module": "linux/suid-find"}]),
                registry, 1)


def test_foothold_modules_declare_user(registry):
    for mod in registry.values():
        if mod.meta.stage == "foothold":
            assert mod.meta.user, mod.id


def test_player_user_comes_from_first_foothold(tmp_path: Path):
    cfg = tmp_path / "box.yml"
    cfg.write_text(
        "name: b\ntype: boot2root\nseed: 1\nchallenges:\n"
        "  - module: web/ssti-greeting\n  - module: linux/sudo-misconfig\n"
    )
    out = tmp_path / "out"
    assert runner.invoke(app, ["build", str(cfg), "-o", str(out)]).exit_code == 0
    roles = yaml.safe_load((out / "ansible/playbook.yml").read_text())[0]["roles"]
    assert roles[1] == {
        "role": "linux_sudo_misconfig",
        "vars": {"flag": roles[1]["vars"]["flag"], "player_user": "dev"},
    }


def test_rendered_jeopardy_apps_are_valid_python(tmp_path: Path):
    cfg = tmp_path / "all.yml"
    cfg.write_text("name: a\ntype: jeopardy\nchallenges:\n  - pick: {category: web, count: 6}\n")
    out = tmp_path / "out"
    assert runner.invoke(app, ["build", str(cfg), "-o", str(out)]).exit_code == 0
    apps = list(out.glob("challenges/*/app.py"))
    assert len(apps) == 6
    for p in apps:
        compile(p.read_text(), str(p), "exec")


def test_build_jeopardy(tmp_path: Path):
    out = tmp_path / "out"
    res = runner.invoke(app, ["build", str(EXAMPLES / "jeopardy.yml"), "-o", str(out)])
    assert res.exit_code == 0, res.output

    compose = yaml.safe_load((out / "compose.yml").read_text())
    assert len(compose["services"]) == 3
    solutions = json.loads((out / "solutions.json").read_text())
    flag = solutions["web/sqli-login"]["flag"]

    app_py = (out / "challenges/web-sqli-login/app.py").read_text()
    assert flag in app_py
    compile(app_py, "app.py", "exec")  # the rendered template is valid Python
    assert "{{" in app_py  # Flask's own template syntax survived rendering

    ctfd = yaml.safe_load((out / "ctfd/web-sqli-login/challenge.yml").read_text())
    assert ctfd["flags"] == [flag] and ctfd["value"] == 150
    assert ctfd["connection_info"].startswith("http://localhost:100")


def test_build_boot2root(tmp_path: Path, registry):
    out = tmp_path / "out"
    res = runner.invoke(app, ["build", str(EXAMPLES / "boot2root.yml"), "-o", str(out)])
    assert res.exit_code == 0, res.output

    playbook = yaml.safe_load((out / "ansible/playbook.yml").read_text())
    roles = playbook[0]["roles"]
    assert roles[0]["role"] == "web_cmdi_ping"
    privesc = {m.role_name for m in registry.values() if m.meta.stage == "privesc"}
    assert roles[1]["role"] in privesc
    # privesc roles know which user the player lands as
    assert all(r["vars"]["player_user"] == "web" for r in roles)
    assert (out / "ansible/roles/web_cmdi_ping/files/app.py").is_file()
    assert (out / "Vagrantfile").is_file()


def test_build_refuses_existing_output(tmp_path: Path):
    res = runner.invoke(app, ["build", str(EXAMPLES / "jeopardy.yml"), "-o", str(tmp_path)])
    assert res.exit_code == 1


def test_theme_assigned_from_seed(registry):
    cfg = make_cfg(challenges=[{"pick": {"category": "web", "count": 3}}])
    challenges = resolve(cfg, registry, seed=1)
    assert all(c.theme in THEME_NAMES for c in challenges)
    # reproducible for a given seed
    again = resolve(cfg, registry, seed=1)
    assert [c.theme for c in challenges] == [c.theme for c in again]


def test_theme_override_forces_every_challenge(registry):
    cfg = make_cfg(theme="bank", challenges=[{"pick": {"category": "web", "count": 3}}])
    assert {c.theme for c in resolve(cfg, registry, seed=1)} == {"bank"}


def test_unknown_theme_rejected():
    with pytest.raises(ValidationError):
        CTFConfig.model_validate(
            {"name": "t", "type": "jeopardy", "theme": "nope",
             "challenges": [{"module": "web/sqli-login"}]}
        )


def test_jeopardy_build_injects_theme(tmp_path: Path):
    out = tmp_path / "out"
    cfg = tmp_path / "t.yml"
    cfg.write_text("name: t\ntype: jeopardy\ntheme: blog\nchallenges:\n  - module: web/sqli-login\n")
    assert runner.invoke(app, ["build", str(cfg), "-o", str(out)]).exit_code == 0
    ctx = out / "challenges" / "web-sqli-login"
    assert (ctx / "theme.py").is_file()
    assert "COPY theme.py" in (ctx / "Dockerfile").read_text()
    svc = yaml.safe_load((out / "compose.yml").read_text())["services"]["web-sqli-login"]
    assert svc["environment"]["PF_THEME"] == "blog"
