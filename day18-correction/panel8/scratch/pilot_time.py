# timing pilot: text encoding throughput on CPU (no scoring)
import signal, sys, time
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(900)
import torch, open_clip
torch.set_num_threads(int(sys.argv[2]))
name, pre = ("ViT-L-14-quickgelu", "openai") if sys.argv[1] == "clip" else ("hf-hub:imageomics/bioclip-2", None)
t0 = time.time(); model, _, _ = open_clip.create_model_and_transforms(name, pretrained=pre); model.eval(); tok = open_clip.get_tokenizer(name)
print("load", round(time.time() - t0, 1), flush=True)
pr = [f"a bad photo of a test word {i}." for i in range(512)]
with torch.no_grad():
    for bs in (128, 256):
        t0 = time.time(); [model.encode_text(tok(pr[i:i + bs])) for i in range(0, 512, bs)]; dt = time.time() - t0
        print(sys.argv[1], "threads", sys.argv[2], "bs", bs, round(512 / dt, 1), "prompts/s", flush=True)
