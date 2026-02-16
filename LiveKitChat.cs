using System;
using System.Collections;
using System.Collections.Generic;
using System.Collections.Concurrent;
using System.IO;
using System.Text;
using LiveKit;
using UnityEngine;

public class LiveKitChat : MonoBehaviour
{
    [Serializable]
    private class LiveKitUnityConfig
    {
        public string url;
        public string roomName;
        public string identity;
        public string token;
        public string topic;
    }

    public Room room;

    [Header("Optional manual override")]
    public string url;
    public string token;

    [Header("Auto config")]
    public bool autoLoadConfig = true;
    public string configPath = "livekit_unity_config.json";
    public bool sendHelloOnConnect = true;
    public string manualText = "hello";
    public KeyCode sendKey = KeyCode.Return;

    private const string DefaultTopic = "chat";
    private string activeTopic = DefaultTopic;
    private bool isConnected;
    private readonly ConcurrentQueue<string> inboundMessages = new ConcurrentQueue<string>();
    public string lastReceivedText;

    IEnumerator Start()
    {
        room = new Room();

        var topic = DefaultTopic;
        if (autoLoadConfig)
        {
            LiveKitUnityConfig cfg;
            var loaded = TryLoadConfig(out cfg);
            if (loaded)
            {
                url = cfg.url;
                token = cfg.token;
                if (!string.IsNullOrWhiteSpace(cfg.topic))
                {
                    topic = cfg.topic;
                }
            }
        }
        activeTopic = topic;

        if (string.IsNullOrWhiteSpace(url) || string.IsNullOrWhiteSpace(token))
        {
            Debug.LogError("LiveKit url/token missing. Generate token first and ensure config file exists.");
            yield break;
        }

        var connect = room.Connect(url, token, new RoomOptions());
        yield return connect;
        if (connect.IsError)
        {
            Debug.LogError($"Failed to connect to LiveKit. Details: {connect}");
            yield break;
        }

        Debug.Log("Connected to LiveKit");
        isConnected = true;

        room.DataReceived += (data, participant, kind, dataTopic) =>
        {
            var text = Encoding.UTF8.GetString(data);
            var sender = participant != null ? participant.Identity : "unknown";
            inboundMessages.Enqueue($"From {sender} ({kind}, topic: {dataTopic}): {text}");
        };

        if (sendHelloOnConnect)
        {
            SendText(manualText);
        }
    }

    void Update()
    {
        string inbound;
        while (inboundMessages.TryDequeue(out inbound))
        {
            lastReceivedText = inbound;
            Debug.Log(inbound);
        }

        if (isConnected && Input.GetKeyDown(sendKey))
        {
            SendText(manualText);
        }
    }

    public void SendText(string text)
    {
        if (!isConnected || room?.LocalParticipant == null)
        {
            Debug.LogWarning("Cannot send: room is not connected.");
            return;
        }

        if (string.IsNullOrWhiteSpace(text))
        {
            Debug.LogWarning("Cannot send empty text.");
            return;
        }

        try
        {
            var payload = Encoding.UTF8.GetBytes(text);
            room.LocalParticipant.PublishData(payload, reliable: true, topic: activeTopic);
            Debug.Log($"Sent ({activeTopic}): {text}");
        }
        catch (Exception ex)
        {
            Debug.LogError($"PublishData failed: {ex.Message}");
        }
    }

    private bool TryLoadConfig(out LiveKitUnityConfig config)
    {
        config = null;
        List<string> searchedPaths;
        var resolvedPath = ResolveConfigPath(out searchedPaths);

        try
        {
            if (string.IsNullOrWhiteSpace(resolvedPath) || !File.Exists(resolvedPath))
            {
                Debug.LogWarning("Config not found. Searched: " + string.Join(" | ", searchedPaths));
                return false;
            }

            var json = File.ReadAllText(resolvedPath);
            config = JsonUtility.FromJson<LiveKitUnityConfig>(json);
            Debug.Log($"Loaded LiveKit config from: {resolvedPath}");
            return config != null;
        }
        catch (Exception ex)
        {
            Debug.LogError($"Failed loading LiveKit config: {ex.Message}");
            return false;
        }
    }

    private string ResolveConfigPath(out List<string> searchedPaths)
    {
        searchedPaths = new List<string>();
        AddCandidatePath(searchedPaths, configPath);
        if (!string.IsNullOrWhiteSpace(configPath) && !Path.IsPathRooted(configPath))
        {
            AddCandidatePath(searchedPaths, Path.Combine(Application.dataPath, "..", configPath));
        }

        AddCandidatePath(searchedPaths, Environment.GetEnvironmentVariable("LIVEKIT_UNITY_CONFIG"));
        AddCandidatePath(searchedPaths, Path.Combine(Directory.GetCurrentDirectory(), "livekit_unity_config.json"));
        AddCandidatePath(searchedPaths, Path.Combine(Application.dataPath, "..", "livekit_unity_config.json"));
        AddCandidatePath(searchedPaths, Path.Combine(Application.dataPath, "..", "..", "livekit_unity_config.json"));

        foreach (var candidate in searchedPaths)
        {
            if (File.Exists(candidate))
            {
                return candidate;
            }
        }

        return null;
    }

    private void AddCandidatePath(List<string> searchedPaths, string path)
    {
        if (string.IsNullOrWhiteSpace(path))
        {
            return;
        }

        try
        {
            var fullPath = Path.GetFullPath(path);
            if (!searchedPaths.Contains(fullPath))
            {
                searchedPaths.Add(fullPath);
            }
        }
        catch
        {
            // Ignore invalid path and continue discovery.
        }
    }
}
