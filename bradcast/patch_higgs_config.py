import json, glob, os

base = glob.glob(r"C:\Users\sshuser\.cache\huggingface\hub\models--bosonai--higgs-audio-v2-generation-3B-base\snapshots\*")[0]
rp = os.path.realpath(os.path.join(base, "config.json"))
c = json.load(open(rp, encoding="utf-8"))

# The checkpoint tensor shapes (q 3072x3072, kv 1024x3072, mlp 8192x3072, 28 layers)
# uniquely identify the text backbone as Llama-3.2-3B. The published text_config is
# empty, so populate it from the known Llama-3.2-3B spec.
llama32_3b = {
    "model_type": "llama",
    "hidden_size": 3072,
    "intermediate_size": 8192,
    "num_hidden_layers": 28,
    "num_attention_heads": 24,
    "num_key_value_heads": 8,
    "head_dim": 128,
    "hidden_act": "silu",
    "max_position_embeddings": 131072,
    "initializer_range": 0.02,
    "rms_norm_eps": 1e-05,
    "rope_theta": 500000.0,
    "rope_scaling": {
        "factor": 32.0,
        "high_freq_factor": 4.0,
        "low_freq_factor": 1.0,
        "original_max_position_embeddings": 8192,
        "rope_type": "llama3",
    },
    "attention_bias": False,
    "attention_dropout": 0.0,
    "mlp_bias": False,
    "tie_word_embeddings": True,
    "torch_dtype": "bfloat16",
    "vocab_size": 128256,
    "pad_token_id": 128001,
    "bos_token_id": 128000,
    "eos_token_id": 128001,
}
tc = c.get("text_config", {}) or {}
tc.update(llama32_3b)
c["text_config"] = tc
json.dump(c, open(rp, "w", encoding="utf-8"), indent=2)
print("POPULATED text_config: hidden=%d layers=%d heads=%d/%d mlp=%d vocab=%d" % (
    tc["hidden_size"], tc["num_hidden_layers"], tc["num_attention_heads"],
    tc["num_key_value_heads"], tc["intermediate_size"], tc["vocab_size"]))
