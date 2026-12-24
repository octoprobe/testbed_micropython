# Zephyr build of MicroPython

## Backgroud

MicroPython may be build for Zephyr
 * NUCLEO_WB55
 * PICO, PICO2  west build --board=rpi_pico

The github pipeline builds these builds, see
 * https://github.com/micropython/micropython/blob/master/tools/ci.sh#L1269
 * https://github.com/micropython/micropython/blob/master/tools/ci.sh#L1312-L1316

## Existing builds using mpbuild
This is how mpbuild builds NUCLEO_WB55:
 * https://reports.octoprobe.org/github_selfhosted_testrun_894/mpbuild/NUCLEO_WB55/docker_stdout.txt
 * docker run --rm -v /home/githubrunner/octoprobe_downloads/git-cache/work/firmware_github-com-micropython-micropython:/home/githubrunner/octoprobe_downloads/git-cache/work/firmware_github-com-micropython-micropython -w /home/githubrunner/octoprobe_downloads/git-cache/work/firmware_github-com-micropython-micropython --user 1001:1001 -e HOME=/tmp micropython/build-micropython-arm:trixie bash -c "git config --global --add safe.directory '*' 2> /dev/null;make -C mpy-cross && make -C ports/stm32 BOARD=NUCLEO_WB55 submodules && make -j 12 -C ports/stm32 BOARD=NUCLEO_WB55 "

This is how mpbuilc builds PICO, PICO2:
 * https://reports.octoprobe.org/github_selfhosted_testrun_894/mpbuild/RPI_PICO_W/docker_stdout.txt
 * docker run --rm -v /home/githubrunner/octoprobe_downloads/git-cache/work/firmware_github-com-micropython-micropython:/home/githubrunner/octoprobe_downloads/git-cache/work/firmware_github-com-micropython-micropython -w /home/githubrunner/octoprobe_downloads/git-cache/work/firmware_github-com-micropython-micropython --user 1001:1001 -e HOME=/tmp micropython/build-micropython-arm:bookworm bash -c "git config --global --add safe.directory '*' 2> /dev/null;make -C mpy-cross && make -C ports/rp2 BOARD=RPI_PICO_W submodules && make -j 12 -C ports/rp2 BOARD=RPI_PICO_W "

## First task

Why do the existing builds use micropython/build-micropython-arm:bookworm / micropython/build-micropython-arm:trixie?

Please abandon micropython/build-micropython-arm:bookworm in favor of micropython/build-micropython-arm:trixie and create a commit.

## Task to implement

Please create two Docker image - or if possible, just one:
 * Build PICO/PICO2
 * Build NUCLEO_WB55

Docker image: Use micropython/build-micropython-arm:trixie as the base, now install west and zephyr (just what is needed, probably no toolchain).

Build PICO/PICO2 and NUCLEO_WB55 and document how to build using docker.
