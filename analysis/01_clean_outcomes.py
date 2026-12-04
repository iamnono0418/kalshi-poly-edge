import csv
rows=[]; bad=0
with open('outcomes.csv') as f:
    f.readline()  # drop broken header
    for line in f:
        line=line.rstrip('\n')
        if not line: continue
        p=line.split(',')
        if len(p)<7: bad+=1; continue
        ticker,event_ticker,series = p[0],p[1],p[2]
        capture_ts = p[-1]
        if p[-2] in ('live','historical'):
            source, settlement_ts, result = p[-2], p[-3], p[-4]
            title = ','.join(p[3:-4])
        else:
            source, settlement_ts, result = 'legacy', p[-2], p[-3]
            title = ','.join(p[3:-3])
        if result not in ('yes','no'): bad+=1; continue
        rows.append([ticker,event_ticker,series,title,result,settlement_ts,source,capture_ts])
with open('outcomes_clean.csv','w',newline='') as f:
    w=csv.writer(f, quoting=csv.QUOTE_MINIMAL)
    w.writerow(['ticker','event_ticker','series','title','result','settlement_ts','source','capture_ts'])
    w.writerows(rows)
print("parsed:",len(rows),"| skipped:",bad)
