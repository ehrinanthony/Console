"""Original 82E02 / 82E242 paired-band AC models.

Cross-coupling resistors are retained. DC coupling capacitors >=2.2uF are
shorted for this audio-band reference. J112 switches use ideal on/off resistance
in parallel with their documented 100k resistors; no transistor distortion.
"""
from circuit_reference import Circuit,gain_pot,np

def e_pair(black=True,high=True,outer_gain=0,mid_gain=0,outer_r=10000,mid_r=10000,q=.5,bell=False,outer_trim=3000,mid_trim=250,compensation=True):
    c=Circuit();c.voltage('in','in')
    c.opamp('sum','0','summinus','out')
    for name,node in [('input','in'),('feedback','out'),('outer','eo'),('mid','mo')]:
        c.resistor('sum'+name,node,'summinus',4750)
    if compensation:c.capacitor('sumfb','out','summinus',(220 if black else 330 if high else 150)*1e-12)
    for prefix,gain,other in [('e',outer_gain,'mo'),('m',mid_gain,'eo')]:
        c.resistor(prefix+'endin','in',prefix+'a',1000)
        c.resistor(prefix+'endout','out',prefix+'b',1000)
        gain_pot(c,prefix+'a',prefix+'b',prefix+'w',gain,25000)
        c.resistor(prefix+'wground',prefix+'w','0',1800)
        c.resistor(prefix+'cross',prefix+'w',other,12000)
    # Mid band: T4/T5 (HMF), T6/T7 (LMF).
    ci=(4.7e-9 if high else 22e-9 if black else 15e-9)
    c.resistor('mfreqA','mw','mi',mid_r+(3000 if black else 4300))
    c.capacitor('min','mi','mn',ci)
    c.resistor('mfreqB','mn','mpre',mid_r+(3600 if black else 5100))
    c.capacitor('mfeedback','mn','mpre',ci)
    c.opamp('mfilter','mq','mn','mpre')
    c.resistor('mqground','mq','0',100000)
    c.resistor('mqa','mql','mq',max(.001,10000*q))
    c.resistor('mqb','mq','mqr',max(.001,10000*(1-q)))
    c.resistor('mqparallel','mql','mqr',1800)
    c.resistor('mqleft','mql','0',470)
    c.resistor('mqright','mqr','mpre',910+mid_trim)
    c.opamp('mpost','0','mpostminus','mo')
    c.resistor('mpostin','mpre','mpostminus',750)
    c.resistor('mpostfb','mpostminus','mo',750+10000*(1-q))
    # Outer band: T1/T2 (HF), T9/T10 (LF).
    c.opamp('efilter','ep','en','epre')
    c.opamp('epost','0','epostminus','eo')
    if high:
        c.resistor('efreqA','ew','ei',max(.001,outer_r))
        if compensation:c.capacitor('efreqcomp','ew','ei',220e-12)
        c.resistor('einput','ei','ec',3000 if black else 4300)
        c.capacitor('einputcap','ec','en',2.2e-9)
        c.resistor('efreqB','en','epre',outer_r+(3600 if black else 5100))
        if compensation:c.capacitor('efbcomp','en','epre',220e-12)
        c.capacitor('ebellcap','en','epole',2.2e-9)
        c.resistor('eplusground','ep','0',5100 if black else 1000)
        c.resistor('eplusfb','ep','epole',(2400 if black else 1800)+outer_trim)
        if black:
            c.resistor('eswitch','epole','epre',.001 if bell else 100000)
            c.resistor('epostin','epre','epostminus',3000)
            c.resistor('epostfb','epostminus','eo',1/(1/43000+1/(33000+(.001 if bell else 100000))))
        else:
            if bell:c.resistor('eswitch','epole','epre',.001)
            if compensation:c.capacitor('eoffcouple','epole','epre',330e-12)
            c.resistor('epostin','epre','epostminus',750)
            c.resistor('epostfb','epostminus','eo',7500)
    else:
        c.resistor('efreqA','ew','ei',max(.001,outer_r))
        if bell:c.capacitor('einputcap','ei','ec',80e-9)
        else:c.resistor('einputshort','ei','ec',.001)
        c.resistor('einput','ec','en',4300)
        c.resistor('efreqB','en','epre',outer_r+(4700 if black else 5100))
        c.capacitor('eoutputcap','en','epre',80e-9)
        c.resistor('eplusground','ep','0',5100 if black else 1000)
        c.resistor('eplusfb','ep','epole',(2400 if black else 1000)+outer_trim)
        if black:
            c.resistor('eswitch','epole','epre',.001 if bell else 100000)
            c.resistor('epostin','epre','epostminus',3000)
            c.resistor('epostfb','epostminus','eo',1/(1/43000+1/(7500+(.001 if bell else 100000))))
        else:
            # Bell bypasses R46; Shelf bypasses C20 and retains R46.
            # The vertical wire from pot terminal 36 to the Shelf contact
            # CROSSES T10's input without a junction dot. It is T9 output,
            # not T10's virtual ground. DC coupling C20 is shorted here.
            if bell:c.resistor('eswitch','epole','epre',.001)
            else:c.resistor('eshelfextra','epole','epre',2200)
            c.resistor('epostin','epre','epostminus',750)
            c.resistor('epostfb','epostminus','eo',3300)
    return c

if __name__=='__main__':
    f=np.geomspace(10,100000,1000)
    for black in (False,True):
     for q in (0,.5,1):
      h=-e_pair(black=black,mid_gain=1,q=q).solve(f,'out')
      print('Black' if black else 'Brown',q,float(20*np.log10(abs(h)).max()),f[np.argmax(abs(h))])
