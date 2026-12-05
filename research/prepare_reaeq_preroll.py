from reaeq_model import *
folder=root/'ReaEQ Investigation';folder.mkdir(exist_ok=True)
for sr in (44100,48000):
 a=np.zeros((sr*2,2),dtype=np.float32);a[sr//2]=[.01,.005]
 wavfile.write(folder/f'Padded Impulse {sr}.wav',sr,a)
