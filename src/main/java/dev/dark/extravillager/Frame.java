package dev.dark.extravillager;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/** One twentieth of a second of a cutscene, server to client. grade: 0 night, 1 memory, 2 raid; cues: sounds to start now, "name volume pitch;...". */
public record Frame(double x, double y, double z, float yaw, float pitch, float fov, String subtitle, String title,
                    float fade, int grade, boolean cut, boolean end, String cues) implements CustomPacketPayload {
    public static final Type<Frame> TYPE = new Type<>(ExtraVillagerMod.id("frame"));
    public static final StreamCodec<FriendlyByteBuf, Frame> CODEC = StreamCodec.of((b, f) -> {
        b.writeDouble(f.x);
        b.writeDouble(f.y);
        b.writeDouble(f.z);
        b.writeFloat(f.yaw);
        b.writeFloat(f.pitch);
        b.writeFloat(f.fov);
        b.writeUtf(f.subtitle);
        b.writeUtf(f.title);
        b.writeFloat(f.fade);
        b.writeByte(f.grade);
        b.writeBoolean(f.cut);
        b.writeBoolean(f.end);
        b.writeUtf(f.cues);
    }, b -> new Frame(b.readDouble(), b.readDouble(), b.readDouble(), b.readFloat(), b.readFloat(), b.readFloat(),
            b.readUtf(), b.readUtf(), b.readFloat(), b.readByte(), b.readBoolean(), b.readBoolean(), b.readUtf()));

    @Override
    public Type<Frame> type() {
        return TYPE;
    }
}
