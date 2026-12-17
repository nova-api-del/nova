from manim import *

class AnglerfishHunt(Scene):
    """Short, original Manim explainer: how an anglerfish uses its luminous lure."""

    def construct(self):
        self.camera.background_color = "#020914"

        title = Text("A LIGHT IN THE ABYSS", font_size=34, color=WHITE, weight=BOLD)
        title.to_edge(UP, buff=0.35)
        kicker = Text("HOW THE ANGLERFISH HUNTS", font_size=17, color="#69D9E8")
        kicker.next_to(title, DOWN, buff=0.12)
        self.play(FadeIn(title, shift=DOWN * 0.15), FadeIn(kicker), run_time=0.8)

        # Stylized original fish silhouette, built from vector shapes (not a still image).
        body = Ellipse(width=4.1, height=2.15, color="#173B55", fill_color="#102A40", fill_opacity=1)
        body.move_to(LEFT * 0.9 + DOWN * 0.15)
        tail = Polygon(
            [-3.0, -0.1, 0], [-4.05, 0.72, 0], [-3.8, -0.15, 0],
            [-4.05, -0.95, 0], color="#315A70", fill_color="#173B55", fill_opacity=1
        )
        tail.set_stroke(width=3)
        head = Circle(radius=0.13, color="#8DB5C8", fill_opacity=1).move_to([0.85, 0.0, 0])
        eye = Circle(radius=0.075, color="#E9F7FF", fill_opacity=1).move_to([0.62, 0.38, 0])
        pupil = Circle(radius=0.032, color="#07111D", fill_opacity=1).move_to([0.65, 0.38, 0])

        upper_jaw = Polygon([0.65, -0.18, 0], [1.75, -0.02, 0], [1.25, -0.48, 0],
                            color="#8DB5C8", fill_color="#102A40", fill_opacity=1)
        lower_jaw = Polygon([0.65, -0.2, 0], [1.72, -0.68, 0], [1.12, -0.58, 0],
                            color="#8DB5C8", fill_color="#102A40", fill_opacity=1)
        teeth = VGroup(*[
            Polygon([x, y, 0], [x + 0.10, y - 0.25, 0], [x + 0.20, y, 0],
                    color="#E7F3F8", fill_color="#E7F3F8", fill_opacity=1)
            for x, y in [(1.00, -0.25), (1.30, -0.30), (1.55, -0.30)]
        ])
        fish = VGroup(tail, body, upper_jaw, lower_jaw, head, eye, pupil, teeth)
        self.play(FadeIn(tail), GrowFromCenter(body), FadeIn(upper_jaw), FadeIn(lower_jaw),
                  FadeIn(head), FadeIn(eye), FadeIn(pupil), FadeIn(teeth), run_time=1.4)

        stalk = CubicBezier([0.55, 0.78, 0], [0.65, 1.65, 0], [1.55, 1.65, 0], [1.5, 1.95, 0])
        lure_core = Circle(radius=0.12, color="#FFF4B0", fill_color="#FFF4B0", fill_opacity=1)
        lure_core.move_to([1.5, 1.95, 0])
        glow1 = Circle(radius=0.25, color="#73E8F4", fill_opacity=0.22, stroke_opacity=0)
        glow2 = Circle(radius=0.43, color="#38BFD9", fill_opacity=0.10, stroke_opacity=0)
        glow1.move_to(lure_core); glow2.move_to(lure_core)
        self.play(Create(stalk), FadeIn(glow2), FadeIn(glow1), FadeIn(lure_core), run_time=1.2)

        label = Text("BIOLUMINESCENT LURE", font_size=18, color="#8DEAF3")
        label.move_to([3.4, 1.35, 0])
        pointer = Arrow([2.85, 1.28, 0], [1.78, 1.92, 0], color="#8DEAF3", buff=0.08)
        self.play(FadeIn(label), GrowArrow(pointer), run_time=0.6)

        prey = Star(n=5, outer_radius=0.16, inner_radius=0.07, color="#D8F6FF",
                    fill_color="#D8F6FF", fill_opacity=1).move_to([4.4, 0.35, 0])
        prey_label = Text("CURIOUS PREY", font_size=16, color="#C6E5F1").next_to(prey, DOWN, buff=0.18)
        self.play(FadeIn(prey), FadeIn(prey_label), run_time=0.5)
        self.play(prey.animate.move_to([1.95, 1.15, 0]), prey_label.animate.move_to([2.0, 0.72, 0]),
                  run_time=2.0, rate_func=smooth)
        self.play(Flash(lure_core, color="#FFF4B0", flash_radius=0.55), run_time=0.5)
        self.play(fish.animate.shift(RIGHT * 0.45), lower_jaw.animate.shift(DOWN * 0.20),
                  upper_jaw.animate.shift(UP * 0.10), FadeOut(prey), FadeOut(prey_label),
                  run_time=0.55, rate_func=there_and_back)

        end = Text("A TINY LIGHT CAN BECOME A DEADLY INVITATION.",
                   font_size=22, color=WHITE, weight=BOLD)
        end.to_edge(DOWN, buff=0.45)
        self.play(FadeIn(end, shift=UP * 0.15), run_time=0.8)
        self.wait(1.0)
