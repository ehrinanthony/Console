"""Keep coefficient initialization in one audio-block call site.

Consolidating the large initializer from @init, @slider and @block into one
path reduced instance-loading time in native REAPER measurements. This changes
initialization scheduling, not the circuit equations or quality settings.
"""
def wrap(text):
    assert 'needs_init' not in text
    old='os_setup();initialize();\n@slider'
    assert text.count(old)==1
    text=text.replace(old,'os_setup();needs_init=1;\n@slider')
    old='os_last_quality!=slider24?(os_setup();initialize(););'
    assert text.count(old)==1
    text=text.replace(old,'os_last_quality!=slider24?(os_setup();needs_init=1;);')
    old='os_last_rate!=srate?(os_setup();initialize(););\nlastsr!=dsp_rate ? initialize();'
    assert text.count(old)==1
    text=text.replace(old,'needs_init || os_last_rate!=srate || lastsr!=dsp_rate ? (os_setup();initialize();needs_init=0;);')
    assert text.count('initialize();')==1
    return text

if __name__=='__main__':
    from pathlib import Path
    root=Path(__file__).resolve().parent.parent
    for name in ('console_eq','sub_master'):
        text=(root/f'Package/Effects/Ehrin/{name}.jsfx').read_text()
        (root/f'tests/runtime/Effects/Ehrin/{name}.jsfx').write_text(text if 'needs_init' in text else wrap(text))
    print('Prepared isolated initialization-only candidates; Package unchanged.')
