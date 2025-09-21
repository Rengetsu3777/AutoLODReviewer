import os
import sys
import re
from importlib import reload
from pprint import pprint

this_path = (os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
workspace_root_path = this_path.replace("MyScript/Library/Perforce", "") #P4Python側で、pathの"../"が対応してないため、これで対応。

sys.path.append([
    workspace_root_path + r"/MyScript/Library/Perforce/lib",
])
sys.path.append(workspace_root_path + r"/MyScript/Library/Perforce/lib")

from P4 import P4, P4Exception
import unreal #unreal を入れると、編集する度にUEエディターを再起動しなくてもよくなる？
import logging 

LOG_PATH = os.path.dirname(os.path.abspath(__file__)) + "/log/AutoLODReviewer.log"

#============================================
# 前提：
#  1. Perforceの .p4config の設定を完了している。（各自の.p4configファイルにP4PORT, P4USER, P4PASSWD, P4CLIENTの設定が記載してある。もしワークスペースが稼働当時から変わってるなら、p4configを修正すべし.）
#  2. P4クラスを継承し、カスタムの子クラスを作成
#============================================

class P4CustomClient():
    """P4を操作するためのインターフェース。Unreal Engine のカスタムツールで使用できる


    Attributes:
        p4: p4のクラスインスタンス
        other_action_checked_out_by_other_list: 他人の操作を示すこれらのシンボルがあるファイルに対して、自分がチェックアウトしてはいけない
    """

    def __init__(self):
        """このクラスを初期化する。
        """

        self.p4 = P4()
        self.p4.cwd = workspace_root_path

        #接続
        self.p4.connect()

        # ログイン
        try:
            self.p4.run_login()
        except P4Exception as pe:
            print( 'Error: login failed exception' )
            return 0

        print("login successed!")

        self.other_action_checked_out_by_other_list = ["edit", "delete", "move/add", "move/delete", "integrate"] #チェックアウトを示すOtherActionの状態
        


    def is_checked_out_by_other(self, path:str)->bool:
        """他人がチェックアウトしているファイルかどうかを返す

        Args:
            path: 対象となるファイルのシステムパス

        Returns: 
            そのファイルがチェックアウトされていたらTrue、されていなければFalse
        """

        file_info = self.p4.run("fstat", path)
        
        #file_infoは配列だが、基本インデックスが0のものと思われる。
        if file_info:

            #他の人が誰もチェックアウト、編集してない時はFalseを返す。
            if(not 'otherAction' in file_info[0]):
                return False

            for action in self.other_action_checked_out_by_other_list:

                #編集したらコンフリクトの可能性のあるアクションのみTrueを返す
                if file_info[0]['otherAction'][0] == action:
                    return True

            return False
        
        

    def check_out_file(self, path:str)->bool:
        """ファイルをチェックアウトする

        Args:
            path: 対象となるファイルのシステムパス
        
        Returns: 
            そのファイルがチェックアウトできたらTrue、できなければFalse
        """

        if not self.is_checked_out_by_other(path):
            self.p4.run('edit', path)
            print("Success: check out " + path)
            return True
        else:
            print("Failed: check out " + path)

        return False

        
    def print_workspace_info(self):
        """ワークスペースの情報を表示するためのデバッグ関数
        """

        print("client: " + self.p4.client)#workspaceの名前。P4Vを参照。
        print("user: " + self.p4.user)
        print("server port: " + self.p4.port)  
        


#========== For Debug ============
def main():
    p4_client = P4CustomClient()
    p4_client.print_workspace_info()
    p4_client.is_checked_out_by_other(workspace_root_path + "GameCreation.uproject")