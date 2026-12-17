"""MOUNA synthetic sensor dataset. SYNTHETIC: for pipeline development only."""
import numpy as np, pandas as pd
rng = np.random.default_rng(42)

# name: label, acc_peak_g, acc_std_g, gyro_peak_dps, mm_velocity_mps (negative = approaching),
#       mm_range_m, P(gsm), P(ble), P(distress_audio), P(gps_fix), gps_speed_mps
S = {
 # positives (potential emergency patterns)
 "grab_and_pull":      (1,(1.8,4.5),(.5,1.4),(120,420),(-2.5,-.3),(.2,1.2),.95,.85,.45,.90,(0,2.5)),
 "push_and_fall":      (1,(2.8,7.5),(.7,2.0),(200,600),(-3.0,-.5),(.2,1.5),.95,.85,.35,.92,(0,1.0)),
 "hitting_struggle":   (1,(2.2,6.0),(.8,1.9),(150,500),(-4.0,1.0),(.2,1.0),.95,.85,.60,.92,(0,.8)),
 "forced_restraint":   (1,(1.3,3.0),(.3,1.0),(60,300),(-.6,.4),(.05,.5),.90,.75,.50,.80,(0,.3)),
 "forced_into_vehicle":(1,(2.0,5.0),(.6,1.5),(120,450),(-2.0,.5),(.1,1.0),.80,.65,.45,.65,(3,18)),
 "followed_then_rush": (1,(1.4,3.5),(.4,1.2),(80,300),(-4.5,-1.2),(.5,4.0),.95,.90,.25,.92,(1.0,4.5)),
 "id_card_snatched":   (1,(2.0,5.5),(.5,1.6),(180,650),(-2.0,3.0),(.1,2.0),.92,.15,.30,.90,(0,3.0)),
 # negatives, including hard negatives
 "walking":            (0,(1.1,1.7),(.1,.35),(20,120),(-1.2,1.2),(1,6),.97,.97,.01,.95,(.8,1.8)),
 "running":            (0,(2.0,3.8),(.6,1.3),(100,320),(-1.5,1.5),(1,6),.95,.95,.02,.93,(2,5)),
 "dancing_exercise":   (0,(1.8,4.0),(.5,1.4),(120,500),(-1.5,1.5),(.5,3),.95,.93,.08,.85,(0,.8)),
 "card_dropped":       (0,(3.0,8.0),(.4,1.5),(150,600),(-.3,.3),(.3,2),.95,.90,.01,.92,(0,1.2)),
 "vehicle_braking":    (0,(1.2,2.5),(.2,.6),(10,80),(-.5,.5),(.5,3),.92,.95,.02,.90,(2,20)),
 "friendly_hug_tug":   (0,(1.3,3.0),(.2,.9),(50,280),(-1.5,.8),(.1,1.0),.96,.95,.08,.93,(0,1.0)),
 "sports_play_contact":(0,(2.0,5.0),(.5,1.5),(120,480),(-3.0,2.0),(.2,2),.95,.90,.20,.90,(0,3.5)),
 "crowd_cheering":     (0,(1.2,2.8),(.2,.8),(30,220),(-1.0,1.0),(.2,1.5),.80,.93,.25,.85,(0,1.0)),
 "tunnel_or_parking":  (0,(1.0,1.8),(.05,.4),(10,100),(-.8,.8),(1,5),.35,.95,.01,.05,(0,12)),
 "battery_or_bt_off":  (0,(1.0,1.6),(.03,.3),(5,80),(-.3,.3),(1,6),.96,.05,.01,.93,(0,1.5)),
}

def vec(mag):
    v = rng.normal(size=3); return mag * v / np.linalg.norm(v)

rows = []
for name,(y,pk,sd,gy,vel,rg,pg,pb,pa,pf,spd) in S.items():
    n = 180 if y else 130
    for i in range(n):
        u = lambda r, j=.12: rng.uniform(*r) * rng.lognormal(0, j)   # jitter blurs class edges
        peak, gpeak = u(pk), u(gy)
        ax, ay, az = vec(peak); gx, gyv, gz = vec(gpeak)
        fix = int(rng.random() < pf)
        subject = int(rng.integers(1, 21))
        rows.append(dict(
            scenario=name, subject_id=f"S{subject:02d}",
            split="test" if subject > 15 else "train",
            ax_g=ax, ay_g=ay, az_g=az, acc_peak_g=peak, acc_std_g=u(sd),
            gx_dps=gx, gy_dps=gyv, gz_dps=gz, gyro_peak_dps=gpeak,
            mm_radial_velocity_mps=rng.uniform(*vel)+rng.normal(0,.3),
            mm_range_m=max(.05, u(rg)), mm_aoa_deg=rng.uniform(-60,60),
            gps_lat=13.0827+rng.normal(0,.03) if fix else np.nan,
            gps_lon=80.2707+rng.normal(0,.03) if fix else np.nan,
            gps_fix=fix, gps_speed_mps=rng.uniform(*spd) if fix else np.nan,
            gsm_connected=int(rng.random()<pg), ble_connected=int(rng.random()<pb),
            distress_audio=int(rng.random()<pa), label=y, data_source="synthetic"))

df = pd.DataFrame(rows).sample(frac=1, random_state=1).reset_index(drop=True)
df.insert(0, "event_id", [f"EV{i:05d}" for i in range(1, len(df)+1)])
df.round(6).to_csv("mouna_sensor_dataset.csv", index=False)
print(len(df), df.label.value_counts().to_dict())
