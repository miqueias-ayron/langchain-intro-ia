Option Explicit
Dim shell, files, result
Set shell = CreateObject("WScript.Shell")
Set files = CreateObject("Scripting.FileSystemObject")
shell.CurrentDirectory = files.GetParentFolderName(WScript.ScriptFullName)
On Error Resume Next
result = shell.Run("uv run --locked chat.py", 0, True)
If Err.Number <> 0 Or result <> 0 Then
    MsgBox "Execute uv run --locked chat.py no terminal da pasta para verificar a inicializacao.", 48, "Xadrez"
End If
