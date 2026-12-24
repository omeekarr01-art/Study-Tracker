# Runs during the APK build: Timer rename, time boxes under the clock, alarm ring.
def edit(path, pairs):
    s = open(path, encoding='utf-8').read()
    for old, new in pairs:
        assert old in s, 'patch.py: not found in ' + path + ': ' + old[:60]
        s = s.replace(old, new, 1)
    open(path, 'w', encoding='utf-8').write(s)

M = 'p/app/src/main/'
J = M + 'java/com/omkar/studytracker/'

boxes = r'''<div class="g2"><div><label>Hours</label><input type="number" id="fch" min="0" max="23" value="${Math.floor(cd/3600)}" data-f="cu"${dis}></div><div><label>Minutes</label><input type="number" id="fcm" min="0" max="59" value="${Math.floor(cd%3600/60)}" data-f="cu"${dis}></div></div>'''
under = r'''<p style="text-align:center;margin:0 0 8px">'''

alarm_js = r'''function al(){const A=window.AndroidFocus;if(!A||!A.alarm)return;const end=S.run&&S.tot&&(S.m!='s'||S.ph=='b')?S.mk+(S.tot-S.pe)*1000:0;
if(end){S.due=end;A.alarm(Math.max(0,end-Date.now())+1500)}else if(!(document.hidden&&Date.now()>=S.due-1000))A.cancelAlarm()}
const ps=()=>{al();'''

ring_js = r'''let RG;function quiet(){clearInterval(RG);RG=0;try{navigator.vibrate(0)}catch(e){}}
function beep(){const A=window.AndroidFocus;if(A&&A.alarm&&(document.hidden||Date.now()-S.due>5000))return;quiet();let n=0;const one=()=>{if(++n>60)return quiet();try{AX=AX||new(window.AudioContext||window.webkitAudioContext)();AX.resume();[0,.2,.4].forEach(t=>{const o=AX.createOscillator(),g=AX.createGain();o.type='square';o.frequency.value=988;g.gain.value=.3;o.connect(g);g.connect(AX.destination);o.start(AX.currentTime+t);o.stop(AX.currentTime+t+.12)})}catch(e){}try{navigator.vibrate([400,200,400])}catch(e){}};one();RG=setInterval(one,1000);
M('<h2>\u23F0 Time is up</h2><button class="b" data-a="x" style="width:100%">Stop alarm</button>')}
document.addEventListener('click',()=>{if(RG)quiet()},true);
function beep0(){'''

edit(M + 'assets/index.html', [
    ("['c','Countdown']", "['c','Timer']"),
    ("'Pomodoro focus':'Countdown'", "'Pomodoro focus':'Timer'"),
    (boxes, ''),
    (under, "${S.m=='c'&&!br?`" + boxes + "`:''}\n" + under),
    ('const ps=()=>{', alarm_js),
    ('function beep(){', ring_js),
])

edit(M + 'AndroidManifest.xml', [(
    '<uses-permission android:name="android.permission.INTERNET"/>',
    '<uses-permission android:name="android.permission.INTERNET"/>\n'
    '<uses-permission android:name="android.permission.USE_EXACT_ALARM"/>\n'
    '<uses-permission android:name="android.permission.SCHEDULE_EXACT_ALARM" android:maxSdkVersion="32"/>')])

edit(J + 'MainActivity.java', [('class Bridge {', r'''class Bridge {
        private android.app.PendingIntent end() {
            return android.app.PendingIntent.getBroadcast(MainActivity.this, 7,
                new Intent(MainActivity.this, AlertReceiver.class).putExtra("end", true),
                android.app.PendingIntent.FLAG_IMMUTABLE | android.app.PendingIntent.FLAG_UPDATE_CURRENT);
        }
        @JavascriptInterface public void alarm(double ms) {
            try {
                getSystemService(android.app.AlarmManager.class).setAlarmClock(
                    new android.app.AlarmManager.AlarmClockInfo(System.currentTimeMillis() + (long) ms, end()), end());
                // the first argument above is only opened if the system alarm icon is tapped
            } catch (Exception e) {}
        }
        @JavascriptInterface public void cancelAlarm() {
            getSystemService(android.app.AlarmManager.class).cancel(end());
            getSystemService(android.app.NotificationManager.class).cancel(3);
        }''')])

# Tapping the alarm icon should open the app, not fire the alarm
edit(J + 'MainActivity.java', [(
    'System.currentTimeMillis() + (long) ms, end()), end());',
    'System.currentTimeMillis() + (long) ms,\n'
    '                        android.app.PendingIntent.getActivity(MainActivity.this, 8, new Intent(MainActivity.this, MainActivity.class),\n'
    '                            android.app.PendingIntent.FLAG_IMMUTABLE)), end());'),
    ('                // the first argument above is only opened if the system alarm icon is tapped\n', '')])

edit(J + 'AlertReceiver.java', [(
    'NotificationManager nm = c.getSystemService(NotificationManager.class);',
    r'''NotificationManager nm = c.getSystemService(NotificationManager.class);
        if (i.getBooleanExtra("end", false)) {
            NotificationChannel a = new NotificationChannel("ring", "Timer alarm", NotificationManager.IMPORTANCE_HIGH);
            a.setSound(android.media.RingtoneManager.getDefaultUri(android.media.RingtoneManager.TYPE_ALARM),
                new android.media.AudioAttributes.Builder().setUsage(android.media.AudioAttributes.USAGE_ALARM).build());
            a.enableVibration(true);
            nm.createNotificationChannel(a);
            Notification n = new Notification.Builder(c, "ring")
                .setSmallIcon(android.R.drawable.ic_lock_idle_alarm)
                .setContentTitle("Time is up").setContentText("Tap to stop the alarm")
                .setCategory(Notification.CATEGORY_ALARM).setAutoCancel(true).setTimeoutAfter(60000)
                .setContentIntent(PendingIntent.getActivity(c, 8, new Intent(c, MainActivity.class), PendingIntent.FLAG_IMMUTABLE))
                .build();
            n.flags |= Notification.FLAG_INSISTENT;
            nm.notify(3, n);
            return;
        }''')])
