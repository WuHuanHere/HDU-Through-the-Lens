"""Lower-resolution surroundings, selected separately from the same PBF."""

from extract import process

if __name__ == "__main__":
    process("surroundings", (120.300, 30.281, 120.379, 30.350), buildings_only=True)
