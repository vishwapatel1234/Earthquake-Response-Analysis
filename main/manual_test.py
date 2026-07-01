import spacy

def main():
    print("Loading the trained NER model...")
    # Load the fine-tuned model
    try:
        nlp = spacy.load("model_1.2j.2")
        print("Model loaded successfully!\n")
    except Exception as e:
        print(f"Error loading model: {e}")
        return

    print("=== Earthquake Response NER Manual Testing ===")
    print("Type 'exit' or 'quit' to stop.")
    
    while True:
        text = input("\nEnter a sentence to test: ")
        if text.lower() in ['exit', 'quit']:
            break
            
        doc = nlp(text)
        print("\n--- Results ---")
        if not doc.ents:
            print("No entities found.")
        else:
            for ent in doc.ents:
                print(f"Entity: '{ent.text}' | Label: {ent.label_}")
        print("---------------")

if __name__ == "__main__":
    main()
