"""极简本地化工具。

实体名与配置流程走 HA 翻译文件（strings.json / translations/*.json）；
这里只处理**状态值**这类由代码算出来、翻译文件覆盖不到的中文文案。
"""
from __future__ import annotations

from homeassistant.core import HomeAssistant


def lang_of(hass: HomeAssistant | None) -> str:
    """当前界面语言（缺省按中文处理）。"""
    if hass is None:
        return "zh"
    return (getattr(hass.config, "language", None) or "zh").lower()


def is_zh(hass: HomeAssistant | None) -> bool:
    return lang_of(hass).startswith("zh")


def t(hass: HomeAssistant | None, zh: str, en: str) -> str:
    """按界面语言二选一：中文界面给 zh，其它语言给 en。"""
    return zh if is_zh(hass) else en
