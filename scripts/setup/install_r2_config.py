#!/usr/bin/env python3
"""Idempotently add AWS SDK + opt-in storage mode to existing Sendix files."""
from pathlib import Path
import re

root = Path(__file__).resolve().parents[2]
pom = root / "backend/pom.xml"
yaml = root / "backend/src/main/resources/application.yaml"

p = pom.read_text()
if '<artifactId>software.amazon.awssdk' in p:
    raise SystemExit('Unexpected AWS SDK pom structure; review dependencies manually')
if '<artifactId>s3</artifactId>' not in p:
    dep = '''        <dependency>
            <groupId>software.amazon.awssdk</groupId>
            <artifactId>s3</artifactId>
            <version>2.60.0</version>
        </dependency>
'''
    if p.count('</dependencies>') != 1:
        raise SystemExit('Unexpected Maven POM: expected exactly one dependencies block')
    p = p.replace('</dependencies>', dep + '    </dependencies>')
    pom.write_text(p)
    print('Added AWS SDK S3 2.60.0 to backend/pom.xml')
else:
    print('AWS S3 dependency already present; not changed')

s = yaml.read_text()
if 'mode: ${SENDIX_STORAGE_MODE:local}' in s:
    print('Storage mode already configured')
elif re.search(r'^\s+mode:\s*', s, flags=re.M):
    raise SystemExit('Found an existing mode property; review application.yaml manually')
else:
    # Only add under the existing sendix.storage.directory stanza.
    pat = r'(?m)^(  storage:\s*\n    directory: [^\n]+\n)'
    if len(re.findall(pat, s)) != 1:
        raise SystemExit('Cannot locate sendix.storage.directory; add mode manually under sendix.storage')
    s = re.sub(pat, r'\1    mode: ${SENDIX_STORAGE_MODE:local}\n', s)
    yaml.write_text(s)
    print('Added sendix.storage.mode=${SENDIX_STORAGE_MODE:local} to application.yaml')
