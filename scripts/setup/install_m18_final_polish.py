#!/usr/bin/env python3
"""Apply the final M18 UI polish safely to a Sendix checkout.

Run at repo root: python3 scripts/setup/install_m18_final_polish.py
The tool refuses to write anything if the expected M18 anchors are missing.
It is safe to run again; previously applied changes are detected.
"""
from pathlib import Path
import os
import re

ROOT = Path(__file__).resolve().parents[2]
TARGETS = {
    "frontend/src/App.tsx": ROOT / "frontend/src/App.tsx",
    "frontend/src/App.css": ROOT / "frontend/src/App.css",
    "frontend/src/i18n.ts": ROOT / "frontend/src/i18n.ts",
    "scripts/tests/test_pattern_ui_polish.sh": ROOT / "scripts/tests/test_pattern_ui_polish.sh",
}
MARKER = "m18-final-polish-20261208"


def single_replace(content: str, before: str, after: str, context: str) -> str:
    count = content.count(before)
    if count != 1:
        raise ValueError(f"{context}: expected one source anchor, found {count}: {before[:100]!r}")
    return content.replace(before, after, 1)


def change_app(content: str) -> str:
    if MARKER in content:
        print("Already updated: frontend/src/App.tsx")
        return content
    if "m18-pairing-review-20261208" not in content:
        raise ValueError("Expected M18 pairing review not found. Install sendix-m18-review-ui first.")
    content = single_replace(content, "/* m18-pairing-review-20261208 */", "/* m18-pairing-review-20261208 */\n/* " + MARKER + " */", "M18 marker")
    content = single_replace(content,
        '          <button type="button" className={`panelInfoButton ${deviceInfoOpen ? \'panelInfoButtonOpen\' : \'\'}`}',
        '          {transfer && <button type="button" className={`panelInfoButton ${deviceInfoOpen ? \'panelInfoButtonOpen\' : \'\'}`}',
        "Hide information until a transfer exists")
    content = single_replace(content,
        "            {t('deviceInformation')}\n          </button>\n        </div>",
        "            {t('deviceInformation')}\n          </button>}\n        </div>",
        "Close conditional Information button")
    content = single_replace(content,
        '          <button type="button" className="reviewInfoLink" onClick={() => { setDeviceInfoOpen(true); setAutoConfirmPaused(true); }}>{t(\'deviceInformation\')}</button>\n',
        '', "Remove duplicate Information action in review notice")
    content = single_replace(content,
        '              <p className="muted caption">{t(\'newCodeHint\')}</p>\n',
        '', "Remove expired hint")
    content = single_replace(content,
        '            <p className="eyebrow">{t(\'createPattern\')}</p>',
        '            <p className="eyebrow patternCreateTitle">{t(\'createPattern\')}</p>',
        "Emphasize sender pattern heading")
    content = single_replace(content,
        '            <p className="patternOrderHint">{t(\'patternOrderHint\')}</p>\n',
        '', "Remove redundant numbered dots instruction")
    content = single_replace(content,
        '      <p className="eyebrow">{t(\'editor\')}</p>\n',
        '', "Remove PACKAGE EDITOR heading")
    return content


def change_css(content: str) -> str:
    if f"/* {MARKER} */" in content:
        print("Already updated: frontend/src/App.css")
        return content
    if '.patternPreviewRow { width:100%; display:flex;' not in content:
        raise ValueError("Expected M18 countdown layout CSS not found")
    # Replace old layout; preserve the watch's track, colors and text styles.
    content = single_replace(content,
        '.patternPreviewRow { width:100%; display:flex; align-items:center; justify-content:center; gap:16px; flex-wrap:wrap; }\n'
        '.patternPreviewRow .patternGridWrap { margin:0; width:min(100%,230px); }\n',
        '/* ' + MARKER + ' */\n'
        '/* Equal side tracks center the grid; the watch sits between it and the right edge. */\n'
        '.patternPreviewRow { width:100%; display:grid; grid-template-columns:minmax(0,1fr) minmax(0,230px) minmax(0,1fr); align-items:center; column-gap:8px; }\n'
        '.patternPreviewRow .patternGridWrap { grid-column:2; width:100%; margin:0; }\n'
        '.patternPreviewRow .patternWatch { grid-column:3; justify-self:center; width:min(104px,100%); height:auto; aspect-ratio:1; flex:none; }\n'
        '.patternCreateTitle { font-size:14px; font-weight:800; letter-spacing:.075em; }\n',
        "Center sender grid and move countdown right")
    # The second Information action is gone, so its style rules are no longer used.
    dead = (
        '.reviewInfoLink { appearance:none; border:1px solid var(--border); background:var(--surface); padding:7px 10px; border-radius:9px;\n'
        '  cursor:pointer; color:var(--text); font-size:12px; font-weight:700; }\n'
        '.reviewInfoLink:hover { color:var(--primary); border-color:var(--primary); }\n'
    )
    if dead in content:
        content = content.replace(dead, '', 1)
    content = single_replace(content,
        '@media (max-width:410px) {\n'
        '  .patternWatch { width:86px; height:86px; flex-basis:86px; }\n'
        '  .patternWatchFace strong { font-size:26px; }\n'
        '  .patternPreviewRow { gap:10px; }\n'
        '  .patternPreviewRow .patternGridWrap { width:min(100%,220px); }\n'
        '}\n',
        '@media (max-width:560px) {\n'
        '  .patternPreviewRow { grid-template-columns:minmax(0,1fr) minmax(0,min(55vw,210px)) minmax(0,1fr); column-gap:4px; }\n'
        '  .patternPreviewRow .patternWatch { width:min(74px,100%); }\n'
        '  .patternWatchFace strong { font-size:clamp(17px,5vw,25px); }\n'
        '  .patternWatchFace span { font-size:10px; }\n'
        '}\n',
        "Mobile countdown layout")
    return content


def change_i18n(content: str) -> str:
    if f"// {MARKER}" in content:
        print("Already updated: frontend/src/i18n.ts")
        return content
    if "correctPattern: 'Correct pattern!'" not in content:
        raise ValueError("M18 translations missing; install the prior M18 patch first")
    content = single_replace(content,
        "export const translations: Record<Language, Record<string, string>> = {",
        f"// {MARKER}\nexport const translations: Record<Language, Record<string, string>> = {{",
        "Translation marker")
    # The `madeBy` key is optional in some Sendix versions; the footer uses
    # `devOnly`.  Support either quote style and keep the original style.
    for key, replacement in [("madeBy", "By"), ("devOnly", "By Feove")]:
        pattern = r"(?m)(\b" + key + r"\s*:\s*)(['\"])((?:\\.|(?!\2).)*)\2"
        content, count = re.subn(
            pattern,
            lambda match: match.group(1) + match.group(2) + replacement + match.group(2),
            content,
        )
        if key == "madeBy" and count == 0:
            # Older frontends don't include this optional translation key.
            continue
        if count != 2:
            raise ValueError(f"Expected two {key} translation values, found {count}")
    # Set the same short instruction in both locales. An older M17 fixture did
    # not have these i18n keys, so insert them when absent.
    if "  fr: {" not in content:
        raise ValueError("Could not identify language sections")
    en, fr = content.split("  fr: {", 1)
    def ensure_pattern_help(section: str, value: str, language: str) -> str:
        found = list(re.finditer(r"(?m)(\bpatternHelp:\s*)'[^']*'", section))
        if len(found) == 1:
            match = found[0]
            return section[:match.start()] + match.group(1) + "'" + value + "'" + section[match.end():]
        if len(found) != 0:
            raise ValueError(f"Unexpected patternHelp definitions in {language}")
        anchor = "correctPattern: "
        if section.count(anchor) != 1:
            raise ValueError(f"Missing {language} correctPattern insertion anchor")
        return section.replace(anchor, "patternHelp: '" + value + "', " + anchor, 1)
    en = ensure_pattern_help(en, "Connect 6–9 dots. Click or drag between them.", "English")
    fr = ensure_pattern_help(fr, "Relie 6 à 9 points. Clique ou glisse entre eux.", "French")
    content = en + "  fr: {" + fr
    # Other stale code references still displayed to the user in some later states.
    content = content.replace('Send again prepares a new pairing code with the same local draft.', 'Send again starts a new pairing with the same local draft.')
    content = content.replace('« Envoyer à nouveau » crée un nouveau code en conservant le brouillon.', '« Envoyer à nouveau » démarre une nouvelle association en conservant le brouillon.')
    content = content.replace('Pairing expired or transfer no longer available. Enter another code.', 'Pairing expired or transfer no longer available. Draw a new pattern.')
    content = content.replace('Association expirée ou transfert indisponible. Saisis un nouveau code.', 'Association expirée ou transfert indisponible. Dessine un nouveau motif.')
    return content


def change_existing_polish_test(content: str) -> str:
    if "Connect 6–9 dots. Click or drag between them." in content:
        print("Already updated: scripts/tests/test_pattern_ui_polish.sh")
        return content
    return single_replace(content,
        "'You can lift your finger.' in i18n and 'Tu peux relâcher.' in i18n",
        "'Connect 6–9 dots. Click or drag between them.' in i18n and 'Relie 6 à 9 points. Clique ou glisse entre eux.' in i18n",
        "Update M17 polish test after simplifying the instructions")


def main() -> None:
    originals = {}
    for name, path in TARGETS.items():
        if not path.is_file():
            raise SystemExit(f"Missing {name}. Run this script inside your Sendix repository.")
        originals[name] = path.read_text(encoding="utf-8")
    try:
        transformed = {
            "frontend/src/App.tsx": change_app(originals["frontend/src/App.tsx"]),
            "frontend/src/App.css": change_css(originals["frontend/src/App.css"]),
            "frontend/src/i18n.ts": change_i18n(originals["frontend/src/i18n.ts"]),
            "scripts/tests/test_pattern_ui_polish.sh": change_existing_polish_test(originals["scripts/tests/test_pattern_ui_polish.sh"]),
        }
    except ValueError as err:
        raise SystemExit(f"M18 final polish stopped without modifying files: {err}")
    if all(originals[name] == content for name, content in transformed.items()):
        print("M18 final polish already installed; no changes needed")
        return
    # Write only after all anchors validated; avoid partial source patching.
    for name, result in transformed.items():
        path = TARGETS[name]
        if result != originals[name]:
            temporary = path.with_suffix(path.suffix + ".m18-new")
            temporary.write_text(result, encoding="utf-8")
            os.replace(temporary, path)
            print(f"Updated: {name}")
    print("M18 final polish installed. Run tests and builds before committing.")


if __name__ == "__main__":
    main()
