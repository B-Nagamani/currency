import os
import time
import yaml
from watchdog.observers import Observer
from watchdog.events import PatternMatchingEventHandler

with open("config.yaml", "r") as f:
    config = yaml.safe_load(f)
watchpaths=config["watcher"]["paths"]

Patterns=config["watcher"]["patterns"]
def on_created(event):
    print(f"File created:{event.src_path} ")
def on_modified(event):
    print(f"File modified:{event.src_path}")

if __name__=="__main__":
    event_handler = PatternMatchingEventHandler(
        patterns=Patterns,
        ignore_directories=True,
        case_sensitive=False
    )
    event_handler.on_created=on_created
    event_handler.on_modified=on_modified
    observer = Observer()
    for path in watchpaths:
        abs_path=os.path.abspath(path)
        if os.path.exists(abs_path):
            observer.schedule(event_handler,path=abs_path,recursive=True)
            print(f"Watching {watchpaths} for {Patterns}")
        else:
            print(f"File not exist")
    observer.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        observer.join()






