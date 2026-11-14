"""Session-scoped participation rewards; these are not verified environmental impact."""
import hashlib
import json

RULES = {'scan': (1, 3), 'disposal': (5, 3), 'report': (5, 2), 'evidence': (3, 3), 'resolution': (10, None)}
LEVELS = [(0, 'Seed'), (25, 'Sprout'), (75, 'Grower'), (150, 'Caretaker'), (300, 'Community steward'), (600, 'Green champion')]


def init_db(db):
    db.execute('''CREATE TABLE IF NOT EXISTS reward_events (
        user_id TEXT NOT NULL, action_key TEXT NOT NULL, kind TEXT NOT NULL,
        points INTEGER NOT NULL, created_at TEXT NOT NULL,
        PRIMARY KEY(user_id,action_key))''')
    db.execute('CREATE INDEX IF NOT EXISTS rewards_user_day ON reward_events(user_id,created_at,kind)')


def fingerprint(*values):
    return hashlib.sha256(json.dumps(values, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def award(db, uid, kind, key, timestamp, eligible=True):
    # Serialize the read/cap/write within the caller's transaction, even when this
    # is the first write on the connection. SQLite's single writer prevents races.
    db.execute('UPDATE reward_events SET points=points WHERE 0')
    old = db.execute('SELECT points FROM reward_events WHERE user_id=? AND action_key=?', (uid, key)).fetchone()
    if old:
        return {'points': 0, 'reason': 'already-recorded'}
    value, cap = RULES[kind]
    count = db.execute('SELECT COUNT(*) FROM reward_events WHERE user_id=? AND kind=? AND created_at>=? AND created_at<? AND points>0', (uid, kind, timestamp[:10], timestamp[:10]+'Z')).fetchone()[0]
    points = value if eligible and (cap is None or count < cap) else 0
    db.execute('INSERT INTO reward_events VALUES(?,?,?,?,?)', (uid, key, kind, points, timestamp))
    return {'points': points, 'reason': 'earned' if points else ('daily-cap' if eligible else 'own-report')}


def progress(db, uid, timestamp):
    rows = db.execute('SELECT kind,points,created_at FROM reward_events WHERE user_id=?', (uid,)).fetchall()
    counts = {kind: sum(r['kind'] == kind and r['points'] > 0 for r in rows) for kind in RULES}
    daily = {kind: sum(r['kind'] == kind and r['points'] > 0 and r['created_at'][:10] == timestamp[:10] for r in rows) for kind in RULES}
    total = sum(r['points'] for r in rows)
    index = max(i for i, (threshold, _) in enumerate(LEVELS) if total >= threshold)
    threshold, name = LEVELS[index]
    next_at = LEVELS[index+1][0] if index+1 < len(LEVELS) else None
    badges = []
    for kind, target, title in [('scan',1,'First scan'),('disposal',1,'Disposal logged'),('report',1,'Issue reporter'),('evidence',1,'Community contributor'),('resolution',1,'Reviewed resolution'),('disposal',10,'Ten disposal logs')]:
        badges.append({'id': kind+'-'+str(target), 'title':title, 'description':f'{target} rewarded {kind} action(s)', 'earned':counts[kind]>=target,'current':min(counts[kind],target),'target':target})
    return {'total_points':total, 'level':{'number':index+1,'name':name,'threshold':threshold,'next_threshold':next_at,'points_into_level':total-threshold,'points_to_next':max(0,next_at-total) if next_at else 0,'progress_percent':round(100*(total-threshold)/(next_at-threshold)) if next_at else 100},
        'counts':counts,'badges':badges,'challenges':[{'id':kind,'title':{'scan':'Scan thoughtfully','disposal':'Log a disposal','report':'Share a local issue','evidence':'Add evidence to another report'}[kind],'current':daily[kind],'target':cap,'points_per_action':value,'completed':daily[kind]>=cap} for kind,(value,cap) in RULES.items() if cap],
        'daily':{'date':timestamp[:10],'counts':daily,'caps':{k:c for k,(_,c) in RULES.items()}},
        'basis':'Participation points for this anonymous browser session only. Scans require an available image classification; disposal logs are self-reported; points do not measure verified waste, carbon savings or official outcomes.', 'rules_url':'/api/progress/rules'}


def rules():
    return {'actions':{k:{'points':v,'daily_cap':c} for k,(v,c) in RULES.items()},'levels':[{'threshold':t,'name':n} for t,n in LEVELS], 'day_boundary':'UTC','notes':['No points for support votes or follows.','Evidence on your own report earns no points.','A moderator-reviewed resolution rewards the report owner once per report.','Clearing private history retains the minimal reward ledger to prevent repeated rewards.','Anonymous sessions are not verified people; points have no monetary value.']}

def award_activity(db, uid, kind, content_key, request_key, timestamp):
    db.execute('UPDATE reward_events SET points=points WHERE 0')
    if request_key is not None:
        key = 'request:'+request_key
        if db.execute('SELECT 1 FROM reward_events WHERE user_id=? AND action_key=?', (uid,key)).fetchone():
            return {'points':0,'reason':'already-recorded'}
    result = award(db, uid, kind, content_key, timestamp)
    if request_key is not None:
        # Zero-point request marker is excluded from reward counts and daily caps.
        db.execute('INSERT INTO reward_events VALUES(?,?,?,?,?)', (uid,key,kind,0,timestamp))
    return result
