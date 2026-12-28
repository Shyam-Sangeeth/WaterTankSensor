"""strip: copy a board without its 3D parts. crop: cut a transparent render down to the board."""
import sys
if sys.argv[1] == "strip":
    import pcbnew
    b = pcbnew.LoadBoard(sys.argv[2])
    for f in b.GetFootprints():
        f.Models().clear()
    pcbnew.SaveBoard(sys.argv[3], b)
else:
    from PIL import Image
    im = Image.open(sys.argv[2]).convert("RGBA")
    im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 200 else 0).getbbox())
    print(im.size, round(im.width / im.height, 3))
    bg = Image.new("RGB", im.size, (30, 70, 50)); bg.paste(im, mask=im.getchannel("A"))
    bg.resize((2000, 1000), Image.LANCZOS).save(sys.argv[3], quality=86)
