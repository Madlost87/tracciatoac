"""Conservative material presets.

Only ``ksPerPixel`` is used by the MVP: it is the default shader in moppius'
exporter and in KinG-InFeT's tested pipeline. Property values: moppius uses
ksAmbient=ksDiffuse=0.4 when nothing is set; we keep those and add the other
variables Kunos' ksPerPixel materials commonly carry, at neutral values.
Certainty of the property list: probable; visual in-game check pending.
"""

from __future__ import annotations

from ..core.model import Material, ShaderProperty, TextureMapping


def ks_per_pixel(name: str, diffuse_texture: str | None) -> Material:
    props = (
        ShaderProperty("ksAmbient", 0.4),
        ShaderProperty("ksDiffuse", 0.4),
        ShaderProperty("ksSpecular", 0.0),
        ShaderProperty("ksSpecularEXP", 1.0),
        ShaderProperty("ksEmissive", value_c=(0.0, 0.0, 0.0)),
        ShaderProperty("ksAlphaRef", 0.0),
    )
    textures = (TextureMapping("txDiffuse", 0, diffuse_texture),) if diffuse_texture else ()
    return Material(name=name, shader="ksPerPixel", properties=props, textures=textures)
