import os

def save_file(file_stream, filename):
    out_dir = '/tmp'
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, filename)
    with open(path, 'wb') as f:
        while True:
            chunk = file_stream.read(8192)
            if not chunk:
                break
            f.write(chunk)
    return path
