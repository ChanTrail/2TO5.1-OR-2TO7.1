"""
立体声转5.1&7.1声道混音工具 v4.1.0 by ChanTrail / Stereo to 5.1 & 7.1 surround mixing tool v4.1.0 by ChanTrail
Web GUI 版本 / Web GUI version

该模块是应用程序主入口，负责启动 Flask Web GUI。
This module is the main application entry point and starts the Flask Web GUI.
"""

from web_mixer import start_web_mixer_setup


def main():
    """
    打印启动信息并打开 Web GUI。
    Print startup information and open the Web GUI.

    Params：
        无 / None

    Returns：
        None: 该函数不返回值 / This function returns no value.
    """
    print("=" * 50)
    print("立体声转5.1&7.1声道混音工具 v4.1.0")
    print("by ChanTrail")
    print("=" * 50)
    print()
    print("正在启动 Web GUI...")
    print()

    start_web_mixer_setup()


if __name__ == "__main__":
    main()
