#!/usr/bin/python3
import sys


def usage():
    print("Usage: read_write_heap.py pid search_string replace_string")
    sys.exit(1)


if len(sys.argv) != 4:
    usage()

pid = sys.argv[1]
search_string = sys.argv[2]
replace_string = sys.argv[3]

if not pid.isdigit():
    usage()

if len(replace_string) > len(search_string):
    print("Error: replace_string is longer than search_string")
    sys.exit(1)

maps_file = f"/proc/{pid}/maps"
mem_file = f"/proc/{pid}/mem"

heap_start = None
heap_end = None


try:
    with open(maps_file, "r") as maps:
        for line in maps:
            if "[heap]" in line:
                addresses = line.split()[0]
                start, end = addresses.split("-")
                heap_start = int(start, 16)
                heap_end = int(end, 16)
                break
except FileNotFoundError:
    print(f"No process with pid {pid}")
    sys.exit(1)
except PermissionError:
    print("Permission denied -- run the script with sudo")
    sys.exit(1)
except OSError:
    print("Could not open maps file")
    sys.exit(1)

if heap_start is None:
    print("Heap not found")
    sys.exit(1)

print(f"Heap: start=0x{heap_start:x} end=0x{heap_end:x} "
      f"(size={heap_end - heap_start} bytes)")


try:
    with open(mem_file, "rb+") as mem:
        mem.seek(heap_start)
        heap = mem.read(heap_end - heap_start)

        index = heap.find(search_string.encode())

        if index == -1:
            print(f"{search_string} not found in the heap")
            sys.exit(1)

        address = heap_start + index
        print(f"Found '{search_string}' at 0x{address:x}")


        replacement = replace_string.encode()
        replacement += b"\x00" * (len(search_string) - len(replace_string))

        mem.seek(address)
        mem.write(replacement)

        print(f"String replaced: '{search_string}' -> '{replace_string}'")

except FileNotFoundError:
    print(f"No process with pid {pid}")
    sys.exit(1)
except PermissionError:
    print("Permission denied -- run the script with sudo")
    sys.exit(1)
except OSError:
    print("Could not access process memory")
    sys.exit(1)

