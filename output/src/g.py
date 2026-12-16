import sys, wave, numpy as np, sherpa_onnx
d=sys.argv[1]
r=sherpa_onnx.OfflineRecognizer.from_transducer(encoder=d+"/encoder.int8.onnx",decoder=d+"/decoder.onnx",joiner=d+"/joiner.onnx",tokens=d+"/tokens.txt",model_type="nemo_transducer",num_threads=4)
for f in sys.argv[2:]:
    w=wave.open(f); a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768
    s=r.create_stream(); s.accept_waveform(16000,a); r.decode_stream(s)
    res=s.result
    print("=====",f, res.text)
    print(" ".join(f"{t}@{ts:.2f}" for t,ts in zip(res.tokens,res.timestamps)))
