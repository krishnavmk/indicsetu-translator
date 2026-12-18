"""Manual real-checkpoint placeholder probe; import has no model download side effects."""


def main():
    # pyrefly: ignore [missing-import]
    import torch
    # pyrefly: ignore [missing-import]
    from model_loader import load_model, load_tokenizer
    # pyrefly: ignore [missing-import]
    from IndicTransToolkit.processor import IndicProcessor

    ip = IndicProcessor(inference=True)

    # Test 1: Let's see if IndicProcessor preserves <ID1> naturally
    text = "He works at <ID1> and takes <ID2> daily."
    batch = ip.preprocess_batch([text], src_lang="eng_Latn", tgt_lang="hin_Deva")
    print("Preprocessed:", batch)

    tokenizer = load_tokenizer("ai4bharat/indictrans2-en-indic-dist-200M")
    model = load_model("ai4bharat/indictrans2-en-indic-dist-200M")

    inputs = tokenizer(batch, return_tensors="pt")
    generated_tokens = model.generate(**inputs, max_length=256)
    decoded = tokenizer.batch_decode(generated_tokens, skip_special_tokens=True)
    print("Raw decoded:", decoded)

    result = ip.postprocess_batch(decoded, lang="hin_Deva")
    print("Postprocessed:", result)


if __name__ == '__main__':
    main()
