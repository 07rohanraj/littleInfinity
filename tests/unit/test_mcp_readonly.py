import json
import os
import subprocess
import sys

from littleinfinity.mcp.stdio import ReadOnlySession


class Repository:
    def search(self,aid,q,limit):return [{'id':'synthetic','evidence_id':'e','title':'Synthetic','excerpt':'Original','corpus_epoch':1}]
    def evidence(self,aid,eid):return {'evidence_id':eid,'revision':1,'text':'x'*4000,'title':'Synthetic'}


def message(i,method,**params):return {'jsonrpc':'2.0','id':i,'method':method,'params':params}


def initialized():
    s=ReadOnlySession(Repository(),('allowed',))
    assert s.handle(message(1,'initialize',protocolVersion='2025-11-25'))['result']['protocolVersion']=='2025-11-25'
    s.handle({'jsonrpc':'2.0','method':'notifications/initialized'})
    return s


def test_initialization_scope_and_read_only_tools():
    s=ReadOnlySession(Repository(),('allowed',))
    assert 'error' in s.handle(message(0,'tools/list'))
    s=initialized();tools=s.handle(message(2,'tools/list'))['result']['tools']
    assert {t['name'] for t in tools}=={'search_evidence','get_evidence'}
    assert all(t['annotations']['readOnlyHint'] for t in tools)
    assert 'error' in s.handle(message(3,'tools/call',name='search_evidence',arguments={'account_id':'other','query':'x'}))
    result=s.handle(message(4,'tools/call',name='search_evidence',arguments={'account_id':'allowed','query':'x'}))
    assert result['result']['isError'] is False
    result=s.handle(message(5,'tools/call',name='get_evidence',arguments={'account_id':'allowed','evidence_id':'e'}))
    payload=json.loads(result['result']['content'][0]['text'])
    assert payload['truncated'] and len(payload['text'])==3000
    assert 'error' in s.handle(message(6,'tools/call',name='delete',arguments={'account_id':'allowed'}))


def test_errors_do_not_echo_repository_secrets():
    s=initialized()
    def fail(*a):raise RuntimeError('SYNTHETIC_DATABASE_PASSWORD')
    s.repository.search=fail
    response=s.handle(message(7,'tools/call',name='search_evidence',arguments={'account_id':'allowed','query':'x'}))
    assert response['result']['isError'] and 'PASSWORD' not in json.dumps(response)


def test_stdio_protocol_synthetic_handshake_and_disabled_default():
    env={**os.environ,'LI_ENABLE_MCP':'0'}
    r=subprocess.run([sys.executable,'-m','littleinfinity.mcp.stdio'],env=env,input='',capture_output=True,text=True)
    assert r.returncode==1 and not r.stdout
    env.update(LI_ENABLE_MCP='1',LI_MCP_ALLOW_CONTENT='1',LI_MCP_ACCOUNT_IDS='["synthetic"]')
    requests=[message(1,'initialize',protocolVersion='2025-11-25'),{'jsonrpc':'2.0','method':'notifications/initialized'},message(2,'tools/list')]
    r=subprocess.run([sys.executable,'-m','littleinfinity.mcp.stdio'],env=env,input='\n'.join(json.dumps(x) for x in requests)+'\n',capture_output=True,text=True)
    assert r.returncode==0 and not r.stderr
    assert len(r.stdout.splitlines())==2
