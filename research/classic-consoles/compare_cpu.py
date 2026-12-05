"""Compare the auditioned and optimized files with identical inputs and settings."""
import argparse
import json
from pathlib import Path

from verify_audio import Effect, Host, PAIR, ROOT, configure, np, performance
from offline_host import FX, compile_host


def make_host(files, label, zig):
    temp=ROOT/"__pycache__"/label
    temp.mkdir(exist_ok=True)
    ir,paths=compile_host(temp,zig,files)
    return Host(ir,paths)


def null_test(hosts, name):
    rng=np.random.default_rng(8024)
    worst=0
    for rate in (44100,48000,96000):
        pair=[Effect(h,name,rate) for h in hosts]
        for effect in pair:
            configure(effect,name)
        for k in range(180):
            for effect in pair:
                if k==3: effect.set("Transformer solver",1)
                if k==8: effect.set("Input drive (dB)",18)
                if k==26: effect.set("Input transformer",0)
                if k==38: effect.set("Input transformer",1)
                if k==49: effect.set("EQ",0)
                if k==53: effect.set("EQ",1)
                if k==72: effect.set("Transformer solver",0)
                if k in (83,86,90) and name=="2448-EQ":
                    effect.set("Module",int(k==86))
                    effect.set("550A High gain (dB)",8)
                if k==100:
                    for label in effect.labels:
                        if name=="A-Range-EQ" and " pass " in label: effect.set(label,1)
                        if name in ("8024-EQ","ISA110-EQ") and " pass (" in label: effect.set(label,3)
            n=(64,511,1024)[k%3]
            signals=rng.normal(0,.08,(2,n))
            outputs=[]
            for effect in pair:
                buf=signals.copy()
                effect.run(*buf)
                outputs.append(buf)
            diff=np.max(abs(outputs[0]-outputs[1]))
            assert np.isfinite(diff)
            worst=max(worst,float(diff))
    assert worst<0.00000001,(name,worst)
    return worst


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("baseline",type=Path)
    parser.add_argument("zig")
    a=parser.parse_args()
    hosts=[make_host(a.baseline,"previous",a.zig),make_host(FX,"optimized",a.zig)]
    result={"absolute_peak_difference":{}, "timing":[]}
    for name in PAIR:
        result["absolute_peak_difference"][name]=null_test(hosts,name)
        for quality in (1,0):
            # Reverse order on the repeat to reduce bias from changing CPU speed.
            times=[[],[]]
            cpu=[[],[]]
            for which in (0,1,1,0):
                row=performance(hosts[which],name,quality,48)
                times[which].append(row["median_ms"])
                cpu[which].append(row["cpu_ms_per_block"])
            old,new=[float(np.mean(x)) for x in times]
            row=dict(effect=name,mode=("Reference","Economy")[quality],previous_ms=old,
                     optimized_ms=new,saving_percent=100*(1-new/old),
                     previous_cpu_ms=np.mean(cpu[0]),optimized_cpu_ms=np.mean(cpu[1]),
                     cpu_saving_percent=100*(1-np.mean(cpu[1])/np.mean(cpu[0])))
            result["timing"].append(row)
            print(row,flush=True)
    (ROOT/"cpu-comparison.json").write_text(json.dumps(result,indent=2)+"\n")

if __name__=="__main__":
    main()
