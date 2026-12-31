from check import *
by={m['stem']:m for m in models}
for name,settings in [('custom_comp_G-Bus',[{},*[{17:-6,19:0,20:2,21:2,24:i} for i in range(1,5)]]),('custom_comp_True_Peak_Limit',[{1:-8,2:-1}]),('Roominator',[{}, {1:15,2:44,5:1}]),('custom_gain_80',[{}]),('custom_filters_Gate_Exp',[{}]),('custom_eq_7-Band_Parametric_EQ',[{2:3}])]:
 for v in settings:run(by[name],v,length=163840 if 'Limit' in name else 65536,bench=True)
entry.exit()
