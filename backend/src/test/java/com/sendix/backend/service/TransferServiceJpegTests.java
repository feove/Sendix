package com.sendix.backend.service;

import org.junit.jupiter.api.Test;

import javax.imageio.ImageIO;
import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import java.util.Arrays;

import static org.junit.jupiter.api.Assertions.*;

class TransferServiceJpegTests {

    private byte[] sampleJpeg() throws Exception {
        var image = new BufferedImage(
                2, 2, BufferedImage.TYPE_INT_RGB);
        var output = new ByteArrayOutputStream();

        assertTrue(ImageIO.write(image, "jpg", output));
        return output.toByteArray();
    }

    @Test
    void acceptsNormalJpeg() throws Exception {
        assertTrue(TransferService.isJpeg(sampleJpeg()));
    }

    @Test
    void acceptsCameraJpegWith400TrailingBytes() throws Exception {
        byte[] jpeg = sampleJpeg();
        byte[] extended = Arrays.copyOf(jpeg, jpeg.length + 400);

        assertTrue(TransferService.isJpeg(extended));
    }

    @Test
    void rejectsExcessiveTrailingBytes() throws Exception {
        byte[] jpeg = sampleJpeg();
        byte[] extended = Arrays.copyOf(jpeg, jpeg.length + 65537);

        assertFalse(TransferService.isJpeg(extended));
    }

    @Test
    void rejectsFakeJpeg() {
        assertFalse(TransferService.isJpeg(
                "Not really a JPEG".getBytes()));
    }
}
