"""Isolated PP-OCRv5 mobile CTC prediction with official Paddle inference files."""
from rg_base import *
import cv2 as cv,numpy as np,math
os.environ.update(PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK='True',FLAGS_use_mkldnn=os.getenv('RG_DNN','1'),GLOG_minloglevel='3')
import paddle
from paddle import inference as inf
cv.setNumThreads(1)
def run():
    path=V/'ppocr'
    q=obj(L/'ppocr.json')
    check(all(sha(path/k)==v for k,v in q['hashes'].items()))
    meta=obj(path/'config.json')
    alphabet=['']+meta['PostProcess']['character_dict']+[' ']
    cfg=inf.Config(str(path/'inference.json'),str(path/'inference.pdiparams'))
    cfg.disable_gpu();cfg.disable_glog_info();cfg.set_cpu_math_library_num_threads(1)
    if os.getenv('RG_DNN','1')=='1':cfg.enable_mkldnn()
    else:cfg.disable_mkldnn()
    net=inf.create_predictor(cfg)
    xin=net.get_input_handle(net.get_input_names()[0])
    out=net.get_output_handle(net.get_output_names()[0])
    print(json.dumps(dict(ready=True,paddle=paddle.__version__,alphabet=len(alphabet))),flush=True)
    while True:
        line=sys.stdin.buffer.readline()
        if not line:break
        b=int(line)
        x=np.frombuffer(sys.stdin.buffer.read(4*b*3*48*320),dtype=np.float32).reshape(b,3,48,320)
        xin.reshape(x.shape);xin.copy_from_cpu(x.copy());net.run()
        y=out.copy_to_cpu()
        check(len(alphabet)==y.shape[-1],str((len(alphabet),y.shape)))
        res=[]
        for idx,scores in zip(y.argmax(-1),y.max(-1)):
            keep=(idx!=0)&np.r_[True,idx[1:]!=idx[:-1]]
            res.append([''.join(alphabet[i] for i in idx[keep]),float(scores[keep].mean()) if keep.any() else 0])
        print(json.dumps(res),flush=True)
if __name__=='__main__':run()
