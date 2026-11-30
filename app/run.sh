#!/usr/bin/with-contenv bash
# glibc's allocator, set so that memory a video decoder has freed goes back to the box
# (compositor/budget.py). By default each thread keeps an arena of its own (up to eight
# a core), and once a buffer of a few MB has been freed, later ones are kept in the arena
# rather than given back (mallopt(3): the mmap threshold rises to the largest freed).
# On a Mac, four threads that had each read a 4K stream's frame still held 860 MB after.
# Here: two arenas, and anything over 256 KB mapped and given back by itself.
export MALLOC_ARENA_MAX=2
export MALLOC_MMAP_THRESHOLD_=262144
exec python3 -m casa_mia
