"""
Seeded random utilities for bpy-city.
Provides reproducible random number generation for procedural content.
"""

import random
import math
from typing import TypeVar, Sequence, Optional

T = TypeVar("T")


class SeededRandom:
    """
    Seeded random number generator for reproducible procedural generation.

    Usage:
        rng = SeededRandom(seed=12345)
        value = rng.random()
        choice = rng.choice(['a', 'b', 'c'])
    """

    def __init__(self, seed: Optional[int] = None):
        """
        Initialize with a seed.

        Args:
            seed: Random seed (None = use system random)
        """
        self._seed = seed if seed is not None else random.randint(0, 2**32 - 1)
        self._rng = random.Random(self._seed)

    @property
    def seed(self) -> int:
        """Get the seed used for this generator."""
        return self._seed

    def random(self) -> float:
        """Return random float in [0.0, 1.0)."""
        return self._rng.random()

    def uniform(self, a: float, b: float) -> float:
        """Return random float in [a, b]."""
        return self._rng.uniform(a, b)

    def randint(self, a: int, b: int) -> int:
        """Return random integer in [a, b] inclusive."""
        return self._rng.randint(a, b)

    def randrange(self, start: int, stop: int, step: int = 1) -> int:
        """Return random integer from range(start, stop, step)."""
        return self._rng.randrange(start, stop, step)

    def choice(self, seq: Sequence[T]) -> T:
        """Return random element from non-empty sequence."""
        return self._rng.choice(seq)

    def choices(
        self,
        population: Sequence[T],
        weights: Optional[Sequence[float]] = None,
        k: int = 1,
    ) -> list[T]:
        """Return k random elements with optional weights."""
        return self._rng.choices(population, weights=weights, k=k)

    def sample(self, population: Sequence[T], k: int) -> list[T]:
        """Return k unique random elements."""
        return self._rng.sample(population, k)

    def shuffle(self, seq: list) -> None:
        """Shuffle list in place."""
        self._rng.shuffle(seq)

    def gauss(self, mu: float, sigma: float) -> float:
        """Return random float from Gaussian distribution."""
        return self._rng.gauss(mu, sigma)

    def triangular(
        self,
        low: float = 0.0,
        high: float = 1.0,
        mode: Optional[float] = None,
    ) -> float:
        """Return random float from triangular distribution."""
        return self._rng.triangular(low, high, mode)

    # Convenience methods for procedural generation

    def bool(self, probability: float = 0.5) -> bool:
        """Return True with given probability."""
        return self._rng.random() < probability

    def vary(self, value: float, variance: float) -> float:
        """
        Return value with random variance.

        Args:
            value: Base value
            variance: Maximum variance (as fraction of value)

        Returns:
            value * (1 + random(-variance, variance))
        """
        return value * (1 + self.uniform(-variance, variance))

    def vary_int(self, value: int, variance: int) -> int:
        """Return integer with random variance."""
        return value + self.randint(-variance, variance)

    def point_in_rect(
        self,
        x_min: float,
        x_max: float,
        y_min: float,
        y_max: float,
    ) -> tuple[float, float]:
        """Return random point within rectangle."""
        return (
            self.uniform(x_min, x_max),
            self.uniform(y_min, y_max),
        )

    def point_in_circle(
        self,
        center_x: float,
        center_y: float,
        radius: float,
    ) -> tuple[float, float]:
        """Return random point within circle (uniform distribution)."""
        # Use rejection sampling for uniform distribution
        while True:
            x = self.uniform(-radius, radius)
            y = self.uniform(-radius, radius)
            if x * x + y * y <= radius * radius:
                return (center_x + x, center_y + y)

    def point_on_circle(
        self,
        center_x: float,
        center_y: float,
        radius: float,
    ) -> tuple[float, float]:
        """Return random point on circle circumference."""
        angle = self.uniform(0, 2 * math.pi)
        return (
            center_x + radius * math.cos(angle),
            center_y + radius * math.sin(angle),
        )

    def weighted_choice(self, options: dict[T, float]) -> T:
        """
        Choose from options with weights.

        Args:
            options: Dict mapping options to weights

        Returns:
            Randomly chosen option
        """
        items = list(options.keys())
        weights = list(options.values())
        return self.choices(items, weights=weights, k=1)[0]

    def color_rgb(
        self,
        hue_range: tuple[float, float] = (0.0, 1.0),
        saturation_range: tuple[float, float] = (0.5, 1.0),
        value_range: tuple[float, float] = (0.5, 1.0),
    ) -> tuple[float, float, float]:
        """
        Generate random color in HSV space, return as RGB.

        Args:
            hue_range: Range for hue (0-1)
            saturation_range: Range for saturation (0-1)
            value_range: Range for value/brightness (0-1)

        Returns:
            RGB tuple (0-1 range)
        """
        import colorsys

        h = self.uniform(*hue_range)
        s = self.uniform(*saturation_range)
        v = self.uniform(*value_range)

        return colorsys.hsv_to_rgb(h, s, v)

    def color_rgba(
        self,
        hue_range: tuple[float, float] = (0.0, 1.0),
        saturation_range: tuple[float, float] = (0.5, 1.0),
        value_range: tuple[float, float] = (0.5, 1.0),
        alpha: float = 1.0,
    ) -> tuple[float, float, float, float]:
        """Generate random RGBA color."""
        r, g, b = self.color_rgb(hue_range, saturation_range, value_range)
        return (r, g, b, alpha)

    def perlin_like(self, x: float, y: float, scale: float = 1.0) -> float:
        """
        Simple noise function (not true Perlin, but useful for variation).

        Returns value in [-1, 1].
        """

        # Simple hash-based noise
        def hash_coord(ix: int, iy: int) -> float:
            n = ix + iy * 57
            n = (n << 13) ^ n
            return 1.0 - ((n * (n * n * 15731 + 789221) + 1376312589) & 0x7FFFFFFF) / 1073741824.0

        x = x * scale
        y = y * scale

        ix = int(math.floor(x))
        iy = int(math.floor(y))

        fx = x - ix
        fy = y - iy

        # Smoothstep
        fx = fx * fx * (3 - 2 * fx)
        fy = fy * fy * (3 - 2 * fy)

        # Interpolate
        v00 = hash_coord(ix, iy)
        v10 = hash_coord(ix + 1, iy)
        v01 = hash_coord(ix, iy + 1)
        v11 = hash_coord(ix + 1, iy + 1)

        v0 = v00 * (1 - fx) + v10 * fx
        v1 = v01 * (1 - fx) + v11 * fx

        return v0 * (1 - fy) + v1 * fy

    def create_child(self, offset: int = 0) -> "SeededRandom":
        """
        Create a child random generator with derived seed.

        Useful for independent but reproducible sub-generators.
        """
        child_seed = (self._seed * 1103515245 + 12345 + offset) % (2**32)
        return SeededRandom(child_seed)


# Global instance for convenience (use with caution - not reproducible across modules)
_global_rng: Optional[SeededRandom] = None


def set_global_seed(seed: int) -> None:
    """Set global random seed."""
    global _global_rng
    _global_rng = SeededRandom(seed)


def get_global_rng() -> SeededRandom:
    """Get global random generator (creates one if needed)."""
    global _global_rng
    if _global_rng is None:
        _global_rng = SeededRandom()
    return _global_rng
