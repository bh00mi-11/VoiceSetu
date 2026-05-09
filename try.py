from transformers import BertTokenizer

tokenizer = BertTokenizer.from_pretrained('bert-base-multilingual-cased')

text = "pm kisan chi next installment keva yenar"
tokens = tokenizer.tokenize(text)
print(tokens)