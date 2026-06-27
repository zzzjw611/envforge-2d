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

