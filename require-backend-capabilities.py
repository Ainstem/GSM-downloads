"""Do not publish identity-login clients before the configured backend is ready."""
import json,time,urllib.request
from urllib.parse import urlparse
URL='https://gsm-delivery.onrender.com/health'
assert urlparse(URL).scheme=='https' and urlparse(URL).hostname=='gsm-delivery.onrender.com'
for attempt in range(8):
    try:
        with urllib.request.urlopen(URL,timeout=15) as stream:
            assert stream.status==200
            raw=stream.read(100001);assert len(raw)<=100000
        health=json.loads(raw)
        assert health['service']=='gsm-library'
        assert type(health.get('discord_login_flow')) is int and health['discord_login_flow']>=1
        assert health.get('conversation_features')==0
        print('Configured GSM backend advertises Discord identity login and zero conversation features')
        break
    except Exception:
        if attempt==7:raise RuntimeError('GSM backend identity-login capability is not deployed; refusing client publication') from None
        time.sleep(3)
