import onnxruntime as ort, numpy as np, subprocess, sys, os, cv2
O='out5'; M=ort.InferenceSession('models/matte/modnet.onnx',providers=['CPUExecutionProvider'])
inp=M.get_inputs()[0]; print(inp.name,inp.shape,[o.name for o in M.get_outputs()])
W,H=720,1280; RW,RH=384,672   # multiples of 32
def predict(rgb):
    x=cv2.resize(rgb,(RW,RH),interpolation=cv2.INTER_AREA).astype(np.float32)/255
    x=(x-0.5)/0.5
    y=M.run(None,{inp.name:x.transpose(2,0,1)[None]})[0][0,0]
    return cv2.resize(y,(W,H),interpolation=cv2.INTER_LINEAR)
if __name__=='__main__':
    n=int(sys.argv[1]) if len(sys.argv)>1 else 0
    os.makedirs(O+'/matte_t',exist_ok=True)
    cap=cv2.VideoCapture(O+'/src5.mp4'); i=0
    while True:
        ok,f=cap.read()
        if not ok or i>n: break
        if i in (0,200,400,600,800):
            a=predict(cv2.cvtColor(f,cv2.COLOR_BGR2RGB))
            vis=np.concatenate([f,cv2.cvtColor((a*255).astype(np.uint8),cv2.COLOR_GRAY2BGR)],1)
            cv2.imwrite(f'{O}/matte_t/{i:04d}.jpg',cv2.resize(vis,None,fx=0.5,fy=0.5))
        i+=1
