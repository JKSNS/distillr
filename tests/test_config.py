from distillr.config import Config


def test_env_override_types(monkeypatch):
    monkeypatch.setenv("DISTILLR_SERIES", "project_of_the_day")
    monkeypatch.setenv("DISTILLR_SOURCES", "arxiv,github")
    monkeypatch.setenv("DISTILLR_MAX_ITEMS_PER_SOURCE", "5")
    monkeypatch.setenv("DISTILLR_RENDER_CARD", "true")
    cfg = Config.load(env_file=None)
    assert cfg.series == "project_of_the_day"
    assert cfg.sources == ("arxiv", "github")
    assert cfg.max_items_per_source == 5
    assert cfg.render_card is True


def test_env_file_is_read(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text('DISTILLR_BACKEND=ollama\nDISTILLR_WATERMARK="@me"\n# comment\n')
    monkeypatch.delenv("DISTILLR_BACKEND", raising=False)
    cfg = Config.load(env_file=env)
    assert cfg.backend == "ollama"
    assert cfg.watermark == "@me"


def test_process_env_wins_over_file(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("DISTILLR_BACKEND=ollama\n")
    monkeypatch.setenv("DISTILLR_BACKEND", "openai")
    cfg = Config.load(env_file=env)
    assert cfg.backend == "openai"


def test_defaults_are_zero_config():
    cfg = Config()
    assert cfg.backend == "auto"
    assert "arxiv" in cfg.sources
    assert cfg.deliver == ("stdout",)
