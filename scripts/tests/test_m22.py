#!/usr/bin/env python3
"""Run in the Sendix root. --api uses localhost, --expiry adds a 61s expiration test."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from http.cookiejar import CookieJar
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.request import build_opener, HTTPCookieProcessor, Request, ProxyHandler
from urllib.error import HTTPError

def check(condition, description):
    if not condition:
        raise SystemExit('FAIL: ' + description)
    print('PASS: ' + description, flush=True)

def source():
    subprocess.run([sys.executable, 'scripts/tests/test_m21_preview.py'], check=True)
    subprocess.run(['node','../scripts/tests/test_m22_scanner.cjs'], cwd='frontend', check=True)
    src=Path('frontend/src')
    backend=Path('backend/src/main/java/com/sendix/backend')
    service=(backend/'service/TransferService.java').read_text()
    scanner=(src/'QrPairing.tsx').read_text()
    app=(src/'App.tsx').read_text()
    css=(src/'ReceivedImage.css').read_text()
    check('opacity 120ms' in css and 'prefers-reduced-motion' in css and '.imageTrigger svg' in css, 'fade and icon target')
    check('track.stop()' in scanner and 'Date.now() + 60000' in scanner and 'onTimeout' in app, 'scanner deadline and release')
    check('getUserMedia' in scanner and 'capture="environment"' in scanner, 'camera and still-photo fallback')
    check('new byte[32]' in service and 'qrDigest(ticket)' in service and 'isCodeExpired()' in service, 'server-generated tickets')
    check('PESSIMISTIC_WRITE' in (backend/'repository/TransferRepository.java').read_text(), 'locking support')
    check('PatternWatch seconds={s}' in app and 'Ticket ticket=' in app, 'both countdown displays')
    check("method === 'pattern'" in app and 'transfer.pairWith(receiverId);' in service and 'transfer.pairWith(receiverId); transfer.markVerificationCodeVerified();' in ' '.join(service.split()), 'pattern and QR both skip the extra code')

class Client:
    def __init__(self):
        self.http=build_opener(ProxyHandler({}),HTTPCookieProcessor(CookieJar()))
        self.request('/sessions','POST',expected=(201,))
    def request(self,path,method='GET',data=None,expected=(200,)):
        req=Request('http://127.0.0.1:8080/api'+path, method=method,
                    data=None if data is None else json.dumps(data).encode(),
                    headers={'Content-Type':'application/json'})
        try:
            reply=self.http.open(req, timeout=12)
        except HTTPError as exc:
            reply=exc
        with reply:
            if reply.status not in expected:
                raise SystemExit(f'FAIL: {path} returned HTTP {reply.status}, expected {expected}')
            return reply.status, json.load(reply) if reply.status<300 else {}

def integration(expiry):
    sender,one,two=Client(),Client(),Client()
    offer=sender.request('/transfers/qr','POST',expected=(201,))[1]
    secret=offer['ticket']
    check(re.fullmatch('[A-Za-z0-9_-]{43}',secret),'QR ticket encoding')
    path='/transfers/'+offer['transfer']['id']
    check(secret not in json.dumps(sender.request(path)[1]),'no ticket on poll')
    claim='/transfers/qr/claim'
    sender.request(claim,'POST',{'ticket':secret},(409,))
    one.request(claim,'POST',{'ticket':'bad'},(400,))
    check(True,'self-pair and malformed QR rejected')
    def attempt(client):
        return client.request(claim,'POST',{'ticket':secret},(200,404,410))
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(attempt,[one,two]))
    winners=[i for i,r in enumerate(results) if r[0]==200]
    check(len(winners)==1,'only one concurrent receiver succeeds')
    index=winners[0]
    winner=[one,two][index]
    result=results[index][1]
    check(result['id']==offer['transfer']['id'] and result['status']=='WAITING_FOR_CONFIRMATION'
          and not result['verificationRequired'] and not result.get('code')
          and not result['senderConfirmed'] and not result['receiverConfirmed'],'QR enters device review without hex')
    two.request(claim,'POST',{'ticket':secret},(404,410))
    check(True,'ticket replay rejected')
    check(sender.request(path+'/confirm','POST')[1]['status']=='WAITING_FOR_CONFIRMATION','one confirmation insufficient')
    check(winner.request(path+'/confirm','POST')[1]['status']=='TRANSFERRING','both confirmations unlock upload')
    if expiry:
        another=sender.request('/transfers/qr','POST',expected=(201,))[1]['ticket']
        check(another!=secret,'fresh ticket for second transfer')
        print('Waiting 61 seconds for expiry...',flush=True)
        time.sleep(61)
        one.request(claim,'POST',{'ticket':another},(404,410))
        check(True,'expired ticket rejected')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--api',action='store_true')
    parser.add_argument('--expiry',action='store_true')
    args=parser.parse_args()
    source()
    if args.api or args.expiry:
        integration(args.expiry)
