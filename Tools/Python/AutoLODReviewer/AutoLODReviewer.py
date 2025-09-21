import os
import sys
import re
from importlib import reload

this_path = (os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
workspace_root_path = this_path.replace("MyScript/Tools/Python/AutoLODReviewer", "") #P4Python側で、pathの"../"が対応してないため、これで対応。

print(workspace_root_path + r"MyScript/Library/Perforce")

sys.path.append(workspace_root_path + r"MyScript/Library/Perforce")#UEだとsys.pathの配列格納はバグる

import logging 
import unreal
#モジュールのリロードも必須。でないとモジュールを編集する度に、UEを毎回再起動してスクリプトを更新する必要がある。
import P4Library
reload(P4Library)


LOG_PATH = os.path.dirname(os.path.abspath(__file__)) + "/log/AutoLODReviewer.log"
CLASS_NAME_STATIC_MESH = "StaticMesh"
#============================================

p4 = P4Library.P4CustomClient()

def main():
    
    args = sys.argv
    if args[1].isdigit():
        min_LOD_for_target_mesh = int(args[1]) #この数値未満の最小LODがLOD生成の対象となる
    else:
        min_LOD_for_target_mesh = 1

    #ログ初期化
    initialize_log_settting()

    # スタティックメッシュアセットを走査。その中でも、LOD設定がないものに対してLOD生成対象のリストを作成。
    
    # アセットブラウザで選択されたスタティックメッシュアセットを取得
    static_mesh_assets = find_None_LOD_props(min_LOD_for_target_mesh)
    review_LOD_setting(static_mesh_assets)

    # LOD生成リストに対して、チェックアウトができるかをチェックし、できたら生成する処理を行う。

    
    print("Info: Success")
    

def initialize_log_settting():
    """ログの設定の初期化
    """

    logging.basicConfig(
        filename=LOG_PATH,
        filemode='w', 
        level=logging.INFO, 
        format='%(message)s', 
        force=True
    )
    
def convert_game_path_to_file_path(game_path: str):
    """ゲームパスをファイルパスに変換する。

    Args:
        game_path: ゲームパス (ex. /Game/~~~)

    Returns:
        str: ファイルパス (ex. C:/~~~/Content/~~~)
    """

    project_content_dir = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()).replace("\\", "/")#プロジェクトのContentディレクトリのフルパス取得

    if game_path.startswith("/Game/"):
        file_path = project_content_dir + game_path[6:] #/Game/を除去して(なので6文字目以降のみ取得)、Contentディレクトリのフルパスと結合
        extension_index = file_path.rfind(".")
        file_path = file_path[:extension_index] + ".uasset" #拡張子を.uassetに変更

        extension_index = game_path.rfind(".")
        stream_path = "//stream7/stream7/Content/" + game_path[6:extension_index] + ".uasset"
        print(stream_path)


        return file_path, stream_path

    else:
        print("Error: Not a valid game path.")
        return None



def find_None_LOD_props(min_LOD_for_target_mesh:int)->list[dict]:
    """Static Meshのアセットの中から、LODが1つしかないものを探す。

    Args:
        min_LOD_for_target_mesh (int): LODを生成する対象となるメッシュのLOD数。この数値以下が対象となる

    Returns:
        list[dict]: 選択したアセットの辞書型オブジェクト
    """
    
    target_assets = []
    
    search_paths = unreal.EditorUtilityLibrary.get_selected_folder_paths()
    
    for search_folder_path in search_paths:
        search_folder_path = search_folder_path.replace("/All", "")

        for asset_path in unreal.EditorAssetLibrary.list_assets(search_folder_path, True, False):#アセットのパス取得(/Game/~~~からはじまるGameパス)
            asset = unreal.EditorAssetLibrary.load_asset(asset_path)
            file_path, stream_path = convert_game_path_to_file_path(asset_path)#システムでのファイルパス
            
            if asset.get_class().get_name() == CLASS_NAME_STATIC_MESH:

                if unreal.EditorStaticMeshLibrary.get_lod_count(asset) <= min_LOD_for_target_mesh:#LODが1つしかないものを対象にする。
                    target_assets.append({"file_path": file_path, "stream_path": stream_path, "asset": asset})#file pathとアセットオブジェクトを辞書型で格納

    return target_assets



def review_LOD_setting(asset_data: list[dict])->None:
    """Static Meshのアセットの中から、LODが1つしかないものを探す。

    Args:
        min_LOD_for_target_mesh (int): LODを生成する対象となるメッシュのLOD数。この数値以下が対象となる
    """

    for single_asset_data in asset_data:

        result = p4.check_out_file(single_asset_data["stream_path"])
        if result:

            #参考： https://www.reddit.com/r/unrealengine/comments/12k36s8/exporting_lod1_for_a_static_mesh_into_fbx/?tl=ja
            #LODの設定（オプション）の規定
            options = unreal.StaticMeshReductionOptions()
            options.reduction_settings = [
               unreal.StaticMeshReductionSettings(1.0, 0.9),
               unreal.StaticMeshReductionSettings(0.6, 0.4),
               unreal.StaticMeshReductionSettings(0.3, 0.1),
               unreal.StaticMeshReductionSettings(0.1, 0.05)
               ]
            options.auto_compute_lod_screen_size = False

            unreal.StaticMeshEditorSubsystem().set_lods(single_asset_data["asset"], options)

            print("Success: LOD Generated")
        else:
            print("Failed: LOD Generated")
    


if __name__ == "__main__":
    main()
