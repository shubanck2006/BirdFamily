using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class BirdFamilyShowcase
{
    private const string ScenePath = "Assets/Scenes/SampleScene.unity";

    [MenuItem("Bird Family/Open Showcase Scene", priority = 20)]
    public static void OpenScene()
    {
        if (EditorApplication.isPlayingOrWillChangePlaymode)
        {
            Debug.LogWarning("Exit Play Mode before opening the Bird Family showcase scene.");
            return;
        }

        if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
            return;

        var scene = EditorSceneManager.OpenScene(ScenePath);
        foreach (var root in scene.GetRootGameObjects())
        {
            var manager = root.GetComponentInChildren<ContentManager>(true);
            if (manager == null)
                continue;

            Selection.activeGameObject = manager.gameObject;
            EditorGUIUtility.PingObject(manager.gameObject);
            return;
        }

        Debug.LogWarning("The showcase scene opened, but its ContentManager was not found.");
    }
}
