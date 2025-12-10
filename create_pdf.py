from reportlab.pdfgen import canvas

def create_dummy_pdf(filename):
    c = canvas.Canvas(filename)
    c.drawString(100, 750, "The capital of France is Paris.")
    c.drawString(100, 730, "The sun rises in the east.")
    c.drawString(100, 710, "Water boils at 100 degrees Celsius.")
    c.save()

if __name__ == "__main__":
    create_dummy_pdf("test.pdf")
    print("Created test.pdf")
