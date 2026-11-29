// Build step: dotnet run compress_payload.cs -- <payload.zip> <payload.zip.br>. BrotliStream caps the window at 4 MB; the encoder allows 16 MB.
using System.Buffers;
using System.IO.Compression;

using var input = File.OpenRead(args[0]);
using var output = File.Create(args[1]);
using var encoder = new BrotliEncoder(11, 24);
var source = new byte[1 << 20]; var target = new byte[1 << 21];
while (true)
{
    var read = input.Read(source, 0, source.Length); var pending = source.AsSpan(0, read);
    OperationStatus status;
    do { status = encoder.Compress(pending, target, out var used, out var written, read == 0); output.Write(target, 0, written); pending = pending[used..]; }
    while (status == OperationStatus.DestinationTooSmall);
    if (read == 0) break;
}
