import sys;sys.path.insert(0,'.')
from qa_core import ADO,Config,API_WIQL,TIMEOUT
a=ADO(Config())
q=r"""SELECT [System.Id] FROM WorkItems WHERE [System.TeamProject]=@project AND [System.IterationPath] UNDER 'Gerencia_Tecnologia\2026 [11 días hábiles]\Sprint 2 Q4 2026' AND [System.WorkItemType] IN ('Historia','Historia técnica','Bug')"""
r=a._req('POST',a._wit(f'wiql?api-version={API_WIQL}'),headers=a._headers(),json={'query':q},timeout=TIMEOUT)
ids=[w['id'] for w in r.json().get('workItems',[])]
print(r.status_code,len(ids),r.text[:300] if r.status_code!=200 else '')
ws=a.get_varios(ids,relations=True)
byid={w['id']:w for w in ws}
ws=[w for w in ws if any(k in w['fields'].get('System.AreaPath','').lower() for k in ('rda','siifa'))]
for w in sorted(ws,key=lambda w:(w['fields'].get('System.AreaPath',''),w['fields']['System.WorkItemType'])):
    f=w['fields']
    if f['System.WorkItemType'] in ('Caso de prueba','Test Case'): continue
    hijos=[int(x['url'].rsplit('/',1)[1]) for x in w.get('relations',[]) if x['rel']=='System.LinkTypes.Hierarchy-Forward']
    print(w['id'],'|',f['System.WorkItemType'],'|',f['System.State'],'|P',f.get('Microsoft.VSTS.Common.Priority'),'|',f.get('System.AreaPath','').split('\\')[-1],'|',(f.get('System.AssignedTo') or {}).get('displayName',''),'|',f['System.Title'][:90],'| hijos',len(hijos))



