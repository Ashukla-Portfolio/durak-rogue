{ pkgs ? import <nixpkgs> {} }:
pkgs.mkShell {
  buildInputs = [
    pkgs.python3                      # CPython 3.14.10 (newest stable, A-05)
    pkgs.python3Packages.pygame       # pygame-ce 2.5.8 (R-01 platform choice)
    pkgs.python3Packages.pytest       # test harness (T-02.1.1, T-02.1.2)
    pkgs.python3Packages.pytest-mock  # monkeypatch/spy helpers for UI tests
  ];

  # Deterministic seeds and no audio device required (R-17: audio out of scope).
  shellHook = ''
    export SDL_AUDIODRIVER=dummy
    export PYTHONDONTWRITEBYTECODE=1
  '';
}