from flask import Flask, render_template, request, redirect, url_for, flash, send_file
import sqlite3, csv, io, os, re
from datetime import datetime
app=Flask(__name__); app.secret_key=os.environ.get('SECRET_KEY','exportiq-local-demo')
DB=os.path.join(os.path.dirname(__file__),'exportiq.db')
def db():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init():
 c=db(); c.executescript('''CREATE TABLE IF NOT EXISTS leads(id INTEGER PRIMARY KEY,name TEXT,company TEXT,role TEXT,email TEXT,phone TEXT,website TEXT,country TEXT,state TEXT,city TEXT,product TEXT,source TEXT,email_status TEXT,outreach TEXT,notes TEXT,score INTEGER,qualification TEXT,created TEXT); CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY,action TEXT,detail TEXT,created TEXT); CREATE TABLE IF NOT EXISTS templates(id INTEGER PRIMARY KEY,name TEXT,subject TEXT,body TEXT,created TEXT);'''); c.commit()
 if c.execute('select count(*) from leads').fetchone()[0]==0:
  samples=[('Olivia Carter','Northstar Home Imports','Senior Buyer','olivia@example.com','+1 713 555 0142','https://northstar.example','United States','Texas','Houston','Decorative lamps','Company website','Valid','Draft ready','DEMO — fictional sample record.'),('Michael Reed','Hearth & Harbor Wholesale','Procurement Manager','m.reed@example.com','+1 212 555 0187','https://hearthharbor.example','United States','New York','New York','Singing bowls','LinkedIn','Valid','Not contacted','DEMO — fictional sample record.'),('Sophia Bennett','Casa Verde Retail Group','Retail Director','sophia@example.com','+44 20 5555 0102','https://casaverde.example','United Kingdom','England','London','Home décor','Trade directory','Unverified','Follow-up','DEMO — fictional sample record.'),('Noah Williams','Pacific Living Stores','Buyer','noah@example.com','+1 415 555 0119','https://pacificliving.example','United States','California','San Francisco','Decorative lamps','Google Maps','Valid','Sent','DEMO — fictional sample record.'),('Ava Thompson','Atelier Maison','Owner','ava@example.com','+33 1 55 55 01 20','https://ateliermaison.example','France','Ile-de-France','Paris','Singing bowls','Manual research','Unverified','Replied','DEMO — fictional sample record.'),('Liam Foster','Urban Nest Marketplace','Category Manager','liam@example.com','+1 312 555 0177','https://urbannest.example','United States','Illinois','Chicago','Home décor','Trade directory','Invalid','Not contacted','DEMO — fictional sample record.')]
  for x in samples:
   score=100; c.execute('insert into leads(name,company,role,email,phone,website,country,state,city,product,source,email_status,outreach,notes,score,qualification,created) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',x+(score,'Qualified',datetime.now().isoformat()))
  c.execute('insert into activity(action,detail,created) values(?,?,?)',('Demo workspace created','Fictional sample records loaded',datetime.now().isoformat()))
 c.commit(); c.close()
def log(a,d):
 c=db(); c.execute('insert into activity(action,detail,created) values(?,?,?)',(a,d,datetime.now().isoformat())); c.commit(); c.close()
def score(d):
 s=25*bool(d.get('company'))+20*bool(d.get('website'))+25*bool(re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$',d.get('email','')))+20*any(k in d.get('role','').lower() for k in ['buyer','procurement','purchasing','wholesale','import','owner','director'])+10*bool(d.get('country'))
 return s,('Qualified' if s>=70 else 'Review' if s>=40 else 'Low confidence')
@app.route('/')
def home():
 c=db(); rows=c.execute('select * from leads order by id desc').fetchall(); activity=c.execute('select * from activity order by id desc limit 6').fetchall(); countries=c.execute('select country,count(*) n from leads group by country').fetchall(); sources=c.execute('select source,count(*) n from leads group by source').fetchall(); statuses=c.execute('select outreach,count(*) n from leads group by outreach').fetchall(); c.close()
 return render_template('home.html',rows=rows[:6],activity=activity,total=len(rows),qualified=sum(x['qualification']=='Qualified' for x in rows),valid=sum(x['email_status']=='Valid' for x in rows),contacted=sum(x['outreach'] in ['Sent','Replied'] for x in rows),countries=countries,sources=sources,statuses=statuses)
@app.route('/leads')
def leads():
 q=request.args.get('q',''); country=request.args.get('country',''); status=request.args.get('status',''); c=db(); sql='select * from leads where 1=1'; args=[]
 if q: sql+=' and (company like ? or name like ? or email like ? or product like ?)'; args += [f'%{q}%']*4
 if country: sql+=' and country=?'; args.append(country)
 if status: sql+=' and qualification=?'; args.append(status)
 rows=c.execute(sql+' order by id desc',args).fetchall(); countries=c.execute("select distinct country from leads where country!=''").fetchall(); c.close(); return render_template('leads.html',rows=rows,countries=countries,q=q,country=country,status=status)
@app.route('/lead',methods=['GET','POST'])
@app.route('/lead/<int:id>',methods=['GET','POST'])
def lead(id=None):
 c=db(); old=c.execute('select * from leads where id=?',(id,)).fetchone() if id else None
 if request.method=='POST':
  fields=['name','company','role','email','phone','website','country','state','city','product','source','email_status','outreach','notes']; d={k:request.form.get(k,'').strip() for k in fields}; s,l=score(d)
  if id: c.execute('update leads set '+','.join(k+'=?' for k in fields)+',score=?,qualification=? where id=?',tuple(d[k] for k in fields)+(s,l,id)); action='Lead updated'
  else: c.execute('insert into leads('+','.join(fields)+',score,qualification,created) values('+','.join('?' for _ in range(17))+')',tuple(d[k] for k in fields)+(s,l,datetime.now().isoformat())); action='Lead added'
  c.commit(); c.close(); log(action,d['company']); flash('Buyer record saved.'); return redirect(url_for('leads'))
 c.close(); return render_template('form.html',old=old)
@app.post('/delete/<int:id>')
def delete(id):
 c=db(); r=c.execute('select company from leads where id=?',(id,)).fetchone(); c.execute('delete from leads where id=?',(id,)); c.commit(); c.close(); log('Lead deleted',r['company'] if r else str(id)); flash('Lead deleted.'); return redirect(url_for('leads'))
@app.route('/discovery',methods=['GET','POST'])
def discovery():
 if request.method=='POST':
  d={k:request.form.get(k,'').strip() for k in ['name','company','role','email','phone','website','country','state','city','product','source','notes']}; c=db(); dup=c.execute("select id from leads where (email!='' and lower(email)=lower(?)) or (company!='' and lower(company)=lower(?) and lower(city)=lower(?))",(d['email'],d['company'],d['city'])).fetchone()
  if dup: c.close(); flash('Possible duplicate detected. Review existing records.'); return redirect(url_for('leads'))
  s,l=score(d); d.update(email_status='Unverified',outreach='Not contacted'); fields=['name','company','role','email','phone','website','country','state','city','product','source','email_status','outreach','notes']; c.execute('insert into leads('+','.join(fields)+',score,qualification,created) values('+','.join('?' for _ in range(17))+')',tuple(d[k] for k in fields)+(s,l,datetime.now().isoformat())); c.commit(); c.close(); log('Prospect captured',d['company']); flash('Prospect added. Verify contact details before outreach.'); return redirect(url_for('leads'))
 return render_template('discovery.html')
@app.route('/qualification')
def qualification():
 c=db(); rows=c.execute('select * from leads order by score desc').fetchall(); c.close(); return render_template('qualification.html',rows=rows)
@app.route('/outreach',methods=['GET','POST'])
def outreach():
 c=db()
 if request.method=='POST':
  c.execute('insert into templates(name,subject,body,created) values(?,?,?,?)',(request.form['name'],request.form['subject'],request.form['body'],datetime.now().isoformat())); c.commit(); c.close(); log('Email template created',request.form['name']); flash('Template saved.'); return redirect(url_for('outreach'))
 rows=c.execute('select * from leads order by company').fetchall(); temps=c.execute('select * from templates order by id desc').fetchall(); c.close(); return render_template('outreach.html',rows=rows,temps=temps)
@app.post('/status')
def status():
 c=db(); c.execute('update leads set outreach=? where id=?',(request.form['outreach'],request.form['id'])); c.commit(); c.close(); flash('Outreach status updated.'); return redirect(url_for('outreach'))
@app.route('/analytics')
def analytics():
 c=db(); country=c.execute('select country,count(*) n from leads group by country').fetchall(); source=c.execute('select source,count(*) n from leads group by source').fetchall(); product=c.execute('select product,count(*) n from leads group by product').fetchall(); c.close(); return render_template('analytics.html',country=country,source=source,product=product)
@app.route('/activity')
def activity():
 c=db(); rows=c.execute('select * from activity order by id desc limit 100').fetchall(); c.close(); return render_template('activity.html',rows=rows)
@app.route('/settings')
def settings(): return render_template('settings.html')
@app.route('/export.csv')
def export():
 c=db(); rows=c.execute('select * from leads').fetchall(); c.close(); out=io.StringIO(); w=csv.writer(out); w.writerow(rows[0].keys() if rows else ['name','company','email']); [w.writerow(tuple(r)) for r in rows]; mem=io.BytesIO(out.getvalue().encode('utf-8-sig')); mem.seek(0); return send_file(mem,mimetype='text/csv',as_attachment=True,download_name='exportiq_leads.csv')
@app.post('/import.csv')
def import_csv():
 f=request.files.get('file')
 if not f: flash('Choose a CSV file.'); return redirect(url_for('leads'))
 reader=csv.DictReader(io.StringIO(f.stream.read().decode('utf-8-sig',errors='replace'))); c=db(); added=skipped=0
 fields=['name','company','role','email','phone','website','country','state','city','product','source','email_status','outreach','notes']
 for row in reader:
  d={k:(row.get(k) or '').strip() for k in fields}
  if not d['company'] and not d['email'] and not d['name']: skipped+=1; continue
  if c.execute("select id from leads where (email!='' and lower(email)=lower(?)) or (company!='' and lower(company)=lower(?) and lower(city)=lower(?))",(d['email'],d['company'],d['city'])).fetchone(): skipped+=1; continue
  s,l=score(d); c.execute('insert into leads('+','.join(fields)+',score,qualification,created) values('+','.join('?' for _ in range(17))+')',tuple(d[k] for k in fields)+(s,l,datetime.now().isoformat())); added+=1
 c.commit(); c.close(); log('CSV import',f'{added} added, {skipped} skipped'); flash(f'Import finished: {added} added, {skipped} skipped.'); return redirect(url_for('leads'))
if __name__=='__main__': init(); app.run(debug=True)
init()
