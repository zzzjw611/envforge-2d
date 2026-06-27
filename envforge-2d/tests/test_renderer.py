from harness.generator import generate_world
from harness.parser import parse_command
from harness.renderer import AsciiRenderer, render_world


def test_renderer_module_imports_without_pygame_requirement():
    assert callable(render_world)


def test_ascii_renderer_outputs_world_text():
    spec = parse_command("create a maze where the agent reaches the exit")
    world = generate_world(spec, seed=1)

    output = AsciiRenderer().render_world(world)

    assert "A" in output
    assert "E" in output


def test_render_world_gracefully_skips_when_pygame_missing(monkeypatch, capsys):
    spec = parse_command("create a maze where the agent reaches the exit")
    world = generate_world(spec, seed=1)

    real_import = __import__

    def fake_import(name, *args, **kwargs):
        if name == "pygame":
            raise ImportError("pygame unavailable in test")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr("builtins.__import__", fake_import)

    rendered = render_world(world, actions=[], delay_ms=0)

    assert rendered is False
    assert "Pygame is not installed" in capsys.readouterr().out
