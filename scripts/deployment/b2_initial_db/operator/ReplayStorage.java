package com.atstudio.atstudio.service.storage;

import java.nio.file.Path;
import org.springframework.core.env.StandardEnvironment;

/** Private media copies only. Both roots are present and fenced before startup. */
public final class ReplayStorage {
    private ReplayStorage() {}

    public static StorageService start(Path pub, Path priv) {
        var storage = new LocalStorageService(pub.toString(), priv.toString(), true, new StandardEnvironment());
        storage.init();
        return storage;
    }
}
