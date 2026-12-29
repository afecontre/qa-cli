import sys,collections;sys.path.insert(0,'.')
from qa_core import ADO,Config,API_WIQL,TIMEOUT
a=ADO(Config())
q=r"""SELECT [System.Id] FROM WorkItems WHERE [System.TeamProject]=@project AND [System.IterationPath] UNDER 'Gerencia_Tecnologia\2026 [11 días hábiles]\Sprint 2 Q4 2026' AND [System.WorkItemType] IN ('Historia','Historia técnica')"""
ids=[w['id'] for w in a._req('POST',a._wit(f'wiql?api-version={API_WIQL}'),headers=a._headers(),json={'query':q},timeout=TIMEOUT).json()['workItems']]
hs=[h for h in a.get_varios(ids) if any(k in h['fields']['System.AreaPath'].lower() for k in ('rda','siifa'))]
for h in sorted(hs,key=lambda h:(h['fields']['System.AreaPath'],h['id'])):
    f=h['fields']
    if f['System.State'] in ('Certificado','Cerrado','Closed','Done'): continue
    hijos=[int(x['url'].rsplit('/',1)[1]) for x in h.get('relations',[]) if x['rel']=='System.LinkTypes.Hierarchy-Forward']
    tcs=[w for w in a.get_varios(hijos,relations=False) if w['fields']['System.WorkItemType']=='Caso de prueba']
    if not tcs: continue
    c=collections.Counter(w['fields']['System.State'] for w in tcs)
    if set(c)<= {'Cerrado'}:
        ini='RDA' if 'rda' in f['System.AreaPath'].lower() else 'SIIFA'
        print(ini,'|',h['id'],'|',f['System.WorkItemType'],'|',f['System.State'],'|',len(tcs),'TCs Cerrado |',(f.get('System.AssignedTo') or {}).get('displayName',''),'|',f['System.Title'][:95])
