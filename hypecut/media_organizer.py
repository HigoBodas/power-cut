from typing import Dict, List, Any
import datetime

def group_clips_by_metadata(clips_props: List[Dict[str, Any]]) -> Dict[str, Dict[str, List[Dict[str, Any]]]]:
    """
    Agrupa clipes (representados por seus dicionários de propriedades)
    por Data e, dentro da Data, por Câmera/Resolução.
    Retorna: { 'Data': { 'Câmera/Resolução': [ clipes... ] } }
    """
    organized = {}
    
    for props in clips_props:
        # Tenta extrair a data ("Date Created", "Creation Date" ou "Date")
        date_str = props.get("Date Created") or props.get("Creation Date") or props.get("Date")
        date_key = "Sem data identificada"
        if date_str:
            # Pega só a parte da data ignorando a hora se tiver
            # Ex: "2026-09-07 14:00:00" -> "2026-09-07"
            parts = date_str.split(" ")
            if parts:
                date_key = parts[0]
                
        # Tenta extrair Câmera/Resolução
        camera_key = props.get("Camera Type") or props.get("Camera #") or props.get("Camera") or props.get("Reel Name")
        if not camera_key:
            res = props.get("Resolution")
            if res:
                camera_key = f"Resolução: {res}"
            else:
                camera_key = "Sem info de câmera/resolução"
        else:
            camera_key = f"Câmera: {camera_key}"
            
        if date_key not in organized:
            organized[date_key] = {}
        if camera_key not in organized[date_key]:
            organized[date_key][camera_key] = []
            
        organized[date_key][camera_key].append(props)
        
    return organized

def apply_organization_to_resolve(project, tree: Dict[str, Dict[str, List[Dict[str, Any]]]]):
    """
    Recebe a árvore aprovada e move os clipes no DaVinci Resolve para as novas pastas.
    """
    media_pool = project.GetMediaPool()
    root_folder = media_pool.GetRootFolder()
    
    for date_key, cameras in tree.items():
        # Cria pasta da data
        date_folder = None
        for sub in root_folder.GetSubFolderList() or []:
            if sub.GetName() == date_key:
                date_folder = sub
                break
        if not date_folder:
            date_folder = media_pool.AddSubFolder(root_folder, date_key)
            
        for camera_key, clips in cameras.items():
            # Cria pasta da câmera
            camera_folder = None
            for sub in date_folder.GetSubFolderList() or []:
                if sub.GetName() == camera_key:
                    camera_folder = sub
                    break
            if not camera_folder:
                camera_folder = media_pool.AddSubFolder(date_folder, camera_key)
                
            # Move os clipes para a pasta da câmera
            items_to_move = [c["__item"] for c in clips if "__item" in c]
            if items_to_move:
                media_pool.MoveClips(items_to_move, camera_folder)
